"""Read a local OpenAPI document without following network or file references."""

import json
from pathlib import Path

import yaml
from openapi_spec_validator import validate

from .client import SentinelError
from .models import ApiInventory, Operation

MAX_BYTES = 1_000_000
METHODS = {"get", "put", "post", "delete", "options", "head", "patch", "trace"}


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise SentinelError("Duplicate mapping keys in OpenAPI document.")
        result[key] = value
    return result


class UniqueSafeLoader(yaml.SafeLoader):
    """Reject ambiguous YAML mappings while retaining safe scalar construction."""


def _yaml_mapping(loader, node):
    pairs = []
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node)
        if not isinstance(key, str):
            raise SentinelError("Use string mapping keys, including quoted YAML response codes.")
        pairs.append((key, loader.construct_object(value_node)))
    return _unique_pairs(pairs)


UniqueSafeLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _yaml_mapping)


def _check_tree(document):
    stack = [(document, 0)]
    count = 0
    while stack:
        node, depth = stack.pop()
        count += 1
        if depth > 50 or count > 20000:
            raise SentinelError("OpenAPI document exceeds depth or node limits.")
        if isinstance(node, dict):
            for key, value in node.items():
                if not isinstance(key, str):
                    raise SentinelError("Use string mapping keys, including quoted YAML response codes.")
                if key in {"$ref", "$dynamicRef"}:
                    if not isinstance(value, str) or not value.startswith("#/"):
                        raise SentinelError("Only local #/ references are supported; external references are blocked.")
                stack.append((value, depth + 1))
        elif isinstance(node, list):
            stack.extend((value, depth + 1) for value in node)


def _resolve(value, document):
    seen = set()
    while isinstance(value, dict) and "$ref" in value:
        ref = value["$ref"]
        if ref in seen:
            raise SentinelError("Cyclic structural reference in OpenAPI document.")
        seen.add(ref)
        try:
            target = document
            for part in ref[2:].split("/"):
                target = target[part.replace("~1", "/").replace("~0", "~")]
            if not isinstance(target, dict):
                raise ValueError()
            value = {**target, **{k: v for k, v in value.items() if k != "$ref"}}
        except (KeyError, TypeError, ValueError):
            raise SentinelError("Unresolved local OpenAPI reference.") from None
    return value


def inventory_from_document(document: dict, *, allow_swagger=False) -> ApiInventory:
    _check_tree(document)
    version = document.get("openapi", "") if isinstance(document, dict) else ""
    legacy = allow_swagger and isinstance(document, dict) and document.get("swagger") == "2.0"
    if legacy:
        if "openapi" in document:
            raise SentinelError("Specify a single API version.")
        version = "2.0"
    elif not isinstance(version, str) or not version.startswith(("3.0.", "3.1.")):
        if allow_swagger:
            raise SentinelError("Use Swagger 2.0 or OpenAPI 3.0 / 3.1.")
        raise SentinelError("Only OpenAPI 3.0 and 3.1 are supported.")
    try:
        validate(document)
    except Exception:
        # Validator messages may embed untrusted document contents.
        raise SentinelError("Invalid OpenAPI document: check info, paths, schemas and local references.") from None
    operations = []
    ids = set()
    for path, raw_item in document.get("paths", {}).items():
        item = _resolve(raw_item, document)
        for method, operation in item.items():
            if method not in METHODS:
                continue
            operation_id = operation.get("operationId", f"{method.upper()} {path}")
            if operation_id in ids:
                raise SentinelError("Operation identifiers must be unique.")
            ids.add(operation_id)
            security = operation.get("security", document.get("security", []))
            parameters = {}
            for parameter in item.get("parameters", []) + operation.get("parameters", []):
                parameter = _resolve(parameter, document)
                parameters[(parameter["name"], parameter["in"])] = parameter
            operations.append(Operation(
                operation_id=operation_id, method=method.upper(), path=path,
                security=security, allows_anonymous=not security or {} in security,
                parameters=list(parameters.values()), responses=operation["responses"],
            ))
    return ApiInventory(
        title=document["info"]["title"], openapi_version=version,
        operations=operations,
        schemas=document.get("definitions", {}) if legacy else document.get("components", {}).get("schemas", {}),
        security_schemes=(document.get("securityDefinitions", {}) if legacy
                          else document.get("components", {}).get("securitySchemes", {})),
        warnings=["Documentation is not proof of runtime access enforcement.",
                  "Server URLs are not used as scan targets. Schema references remain local references."],
    )


def parse_openapi(path: str | Path) -> ApiInventory:
    path = Path(path)
    if path.suffix.lower() not in {".json", ".yaml", ".yml"}:
        raise SentinelError("Select a local .json, .yaml or .yml OpenAPI file.")
    try:
        with path.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
    except OSError:
        raise SentinelError("Cannot read a valid UTF-8 JSON/YAML OpenAPI file.") from None
    return inventory_from_document(load_document(raw, path.suffix.lower()))


def load_document(raw: bytes, suffix: str):
    if suffix not in {".json", ".yaml", ".yml"}:
        raise SentinelError("Select a .json, .yaml or .yml file.")
    try:
        if len(raw) > MAX_BYTES:
            raise SentinelError("OpenAPI file exceeds the 1 MB limit.")
        content = raw.decode("utf-8-sig")
        if suffix == ".json":
            document = json.loads(content, object_pairs_hook=_unique_pairs)
        else:
            # Avoid alias expansion and cyclic YAML objects before constructing a tree.
            if any(isinstance(token, yaml.tokens.AliasToken) for token in yaml.scan(content)):
                raise SentinelError("YAML aliases are not supported; use local OpenAPI references.")
            document = yaml.load(content, Loader=UniqueSafeLoader)
    except (OSError, UnicodeError, ValueError, yaml.YAMLError, RecursionError):
        raise SentinelError("Cannot read a valid UTF-8 JSON/YAML OpenAPI file.") from None
    return document

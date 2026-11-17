import json

import pytest
import yaml

from api_sentinel.bookstore import create_app
from api_sentinel.client import SentinelError
from api_sentinel.openapi import MAX_BYTES, inventory_from_document, parse_openapi


def spec():
    return {"openapi": "3.1.0", "info": {"title": "Test", "version": "1"},
            "security": [{"Bearer": []}],
            "components": {"securitySchemes": {"Bearer": {"type": "http", "scheme": "bearer"}},
                           "parameters": {"Limit": {"name": "limit", "in": "query", "schema": {"type": "integer"}}}},
            "paths": {"/api/books": {
                "parameters": [{"$ref": "#/components/parameters/Limit"}],
                "get": {"responses": {"200": {"description": "OK"}}},
                "post": {"security": [], "responses": {"201": {"description": "Created"}}},
                "head": {"security": [{}, {"Bearer": []}], "responses": {"200": {"description": "OK"}}}}}}


@pytest.mark.parametrize("extension", ["json", "yaml", "yml"])
def test_json_yaml_inventory(tmp_path, extension):
    document = create_app().openapi()
    file = tmp_path / f"spec.{extension}"
    file.write_text(json.dumps(document) if extension == "json" else yaml.safe_dump(document), encoding="utf-8")
    inventory = parse_openapi(file)
    assert len(inventory.operations) == 5
    assert "Order" in inventory.schemas
    order = next(op for op in inventory.operations if op.operation_id == "get_order")
    assert order.method == "GET" and not order.allows_anonymous
    assert order.parameters[0]["name"] == "order_id"
    assert "200" in order.responses


@pytest.mark.parametrize("version", ["3.0.3", "3.1.0"])
def test_security_inheritance_overrides_and_optional_auth(version):
    document = spec()
    document["openapi"] = version
    operations = inventory_from_document(document).operations
    assert [op.allows_anonymous for op in operations] == [False, True, True]
    assert operations[0].security == [{"Bearer": []}]
    assert operations[0].operation_id == "GET /api/books"
    assert operations[0].parameters[0]["name"] == "limit"


def test_operation_parameters_override_path_parameters():
    document = spec()
    document["paths"]["/api/books"]["get"]["parameters"] = [
        {"name": "limit", "in": "query", "schema": {"type": "integer", "maximum": 10}}]
    parameters = inventory_from_document(document).operations[0].parameters
    assert len(parameters) == 1
    assert parameters[0]["schema"]["maximum"] == 10


@pytest.mark.parametrize("ref", ["https://example.com/spec.json", "file:///private.json", "other.yaml#/X"])
def test_external_reference_rejected_before_validator(monkeypatch, ref):
    document = spec()
    document["components"]["schemas"] = {"External": {"$ref": ref}}
    monkeypatch.setattr("api_sentinel.openapi.validate", lambda _: pytest.fail("External ref reached validator"))
    with pytest.raises(SentinelError, match="external references"):
        inventory_from_document(document)


@pytest.mark.parametrize("document", [None, [], {}, {"openapi": "2.0"},
    {"openapi": "3.1.0", "paths": {}},
    {"openapi": "3.1.0", "info": {"title": "x", "version": "1"}, "paths": {"bad": {}}}])
def test_invalid_documents_rejected(document):
    with pytest.raises(SentinelError):
        inventory_from_document(document)


def test_unresolved_reference():
    document = spec()
    document["paths"]["/api/books"]["parameters"] = [{"$ref": "#/components/parameters/Missing"}]
    with pytest.raises(SentinelError):
        inventory_from_document(document)


@pytest.mark.parametrize("content", ["a: &a [*a]", "!!python/object/apply:os.system ['echo unsafe']", "{broken"])
def test_bad_yaml(tmp_path, content):
    file = tmp_path / "bad.yaml"
    file.write_text(content)
    with pytest.raises(SentinelError):
        parse_openapi(file)


def test_size_path_and_depth_limits(tmp_path):
    file = tmp_path / "big.json"
    file.write_bytes(b" " * (MAX_BYTES + 1))
    with pytest.raises(SentinelError, match="1 MB"):
        parse_openapi(file)
    with pytest.raises(SentinelError):
        parse_openapi(tmp_path / "missing.json")
    with pytest.raises(SentinelError):
        parse_openapi(tmp_path / "unsupported.txt")
    document = spec()
    node = document
    for _ in range(55):
        node["nested"] = {}
        node = node["nested"]
    with pytest.raises(SentinelError, match="depth"):
        inventory_from_document(document)


@pytest.mark.parametrize("name,content", [("duplicate.json", '{"openapi":"3.1.0","openapi":"3.0.3"}'),
    ("duplicate.yaml", "openapi: 3.1.0\nopenapi: 3.0.3"),
    ("codes.yaml", "responses:\n  200: {description: OK}")])
def test_ambiguous_mapping_rejected(tmp_path, name, content):
    file = tmp_path / name
    file.write_text(content)
    with pytest.raises(SentinelError):
        parse_openapi(file)

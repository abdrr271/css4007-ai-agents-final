"""Offline documentation review. No model, client, or target selection."""

from .client import SentinelError
from .openapi import _resolve, inventory_from_document, load_document


def review(raw: bytes, suffix: str):
    doc = load_document(raw, suffix)
    try:
        inventory = inventory_from_document(doc, allow_swagger=True)
        schemes = [{"name": name, "type": _resolve(value, doc).get("type", "unknown")}
                   for name, value in inventory.security_schemes.items() if not name.startswith("x-")]
        rows = []
        for op in inventory.operations:
            item = _resolve(doc["paths"][op.path], doc)
            local = "security" in item[op.method.lower()]
            source = "Operation" if local else "Global" if "security" in doc else "Unspecified"
            if source == "Unspecified":
                access = "Undeclared"
            elif not op.allows_anonymous:
                access = "Required"
            elif any(op.security):
                access = "Optional"
            else:
                access = "Anonymous"
            rows.append(dict(method=op.method, path=op.path, access=access, source=source,
                             requirements=op.security, parameters=len(op.parameters),
                             responses=list(op.responses)))
    except SentinelError:
        raise
    except Exception:
        raise SentinelError("Cannot interpret this specification. Check its structure and local references.") from None

    notes = []
    if not rows:
        notes.append("No HTTP operations are documented under paths. Add operations before reviewing access.")
    if any(r["access"] == "Undeclared" for r in rows):
        notes.append("Document a global security requirement or explicitly declare the intended access per operation.")
    if any(r["access"] == "Anonymous" for r in rows):
        notes.append("Confirm that anonymous access is intentional and describe which data is public.")
    if any(r["access"] == "Optional" for r in rows):
        notes.append("Document how the response differs between anonymous and authenticated callers.")
    if any(r["access"] == "Required" for r in rows):
        notes.append("Document required roles or ownership rules in addition to the authentication scheme.")
    if any(r["access"] == "Required" and not {"401", "403", "4XX", "default"}.intersection(r["responses"])
           for r in rows):
        notes.append("Include the expected authorization error responses for protected operations.")
    declared = {s["name"] for s in schemes}
    if any(name not in declared for r in rows for group in r["requirements"] for name in group):
        notes.append("Match each security requirement to a declared scheme name.")
    return dict(title=inventory.title, version=inventory.openapi_version, schemes=schemes,
                schemas=len(inventory.schemas), operations=rows, recommendations=notes,
                scope="Documentation only. No API calls were made. Runtime enforcement remains unverified.")

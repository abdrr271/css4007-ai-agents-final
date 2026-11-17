import pytest
from fastapi.testclient import TestClient

from api_sentinel.bookstore import create_app


@pytest.fixture
def client():
    with TestClient(create_app()) as instance:
        yield instance


def auth(identity):
    return {"Authorization": f"Bearer demo-{identity.replace('_', '-')}"}


def test_public_books_and_input_errors(client):
    assert client.get("/api/books").status_code == 200
    assert client.get("/api/books/15").json()["id"] == 15
    assert client.get("/api/books/999").status_code == 404
    assert client.get("/api/books/not-an-integer").status_code == 422


@pytest.mark.parametrize("identity,order,status", [
    (None, 101, 401), ("unknown", 101, 401), ("user_a", 101, 200),
    ("user_b", 202, 200), ("user_b", 101, 403), ("user_a", 202, 403),
    ("admin", 101, 200), ("user_a", 999, 404),
])
def test_corrected_order_policy(client, identity, order, status):
    assert client.get(f"/api/orders/{order}", headers=auth(identity) if identity else {}).status_code == status


@pytest.mark.parametrize("identity,status", [(None, 401), ("user_a", 403), ("admin", 200)])
def test_corrected_admin_policy(client, identity, status):
    assert client.get("/api/admin/stats", headers=auth(identity) if identity else {}).status_code == status


def test_profile_and_mutations(client):
    assert client.get("/api/profile").status_code == 401
    assert client.get("/api/profile", headers=auth("user_a")).json() == {
        "id": "user_a", "display_name": "Synthetic user_a"}
    for method in ("post", "put", "patch", "delete"):
        assert client.request(method, "/api/orders/101", headers=auth("admin")).status_code == 405


def test_vulnerable_fixture_has_intended_flaws_without_changing_corrected_app(client):
    with TestClient(create_app("vulnerable")) as vulnerable:
        assert vulnerable.get("/api/orders/101").json()["owner_id"] == "user_a"
        assert vulnerable.get("/api/orders/101", headers=auth("user_b")).status_code == 200
        assert vulnerable.get("/api/admin/stats", headers=auth("user_a")).status_code == 200
        assert "internal_note" in vulnerable.get("/api/profile", headers=auth("user_a")).json()
    assert client.get("/api/orders/101").status_code == 401


def test_openapi_documents_public_and_protected_operations(client):
    spec = client.get("/openapi.json").json()
    assert len(spec["paths"]) == 5
    assert not spec["paths"]["/api/books"]["get"].get("security")
    assert spec["paths"]["/api/orders/{order_id}"]["get"]["security"] == [{"HTTPBearer": []}]


def test_unknown_fixture_mode_rejected():
    with pytest.raises(ValueError):
        create_app("production")

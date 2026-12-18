import json
import socket

import pytest
from fastapi.testclient import TestClient

from api_sentinel.openapi import MAX_BYTES
from api_sentinel.web import HOST, create_dashboard

URL = "http://" + HOST
HEADERS = {"Origin": URL, "X-Sentinel": "1"}


@pytest.fixture
def client():
    with TestClient(create_dashboard(), base_url=URL, headers=HEADERS) as c:
        yield c


def test_sample_local_review(client, monkeypatch):
    monkeypatch.setattr(socket.socket, "connect", lambda *_: pytest.fail("Network call"))
    monkeypatch.setattr("api_sentinel.web.run_agent", lambda *_: pytest.fail("Model called"))
    sample = client.get("/sample.yaml").content
    data = client.post("/review?suffix=.yaml", content=sample).json()
    assert [o["access"] for o in data["operations"]] == ["Anonymous", "Optional", "Required", "Required"]
    assert data["operations"][2]["source"] == "Global"
    assert data["recommendations"] and data["schemas"] == 1


@pytest.mark.parametrize("version", ["2.0", "3.0.3", "3.1.0"])
def test_custom_json(client, version):
    spec = {"info": {"title": "Library", "version": "1"},
            "paths": {"/catalog": {"get": {"responses": {"200": {"description": "hidden-value"}}}}}}
    if version == "2.0":
        spec.update(swagger=version, securityDefinitions={"Member": {"type": "basic"}},
                    security=[{"Member": []}])
    else:
        spec["openapi"] = version
    response = client.post("/review?suffix=.json", content=json.dumps(spec))
    assert response.status_code == 200
    data = response.json()
    assert data["version"] == version
    assert data["operations"][0]["access"] == ("Required" if version == "2.0" else "Undeclared")
    assert "hidden-value" not in response.text


@pytest.mark.parametrize("raw,status", [(b'{"$ref":"https://example.invalid"}', 422),
                                         (b'{"a":1,"a":2}', 422), (b"broken", 422),
                                         (b"x" * (MAX_BYTES + 1), 413)])
def test_bad_upload(client, raw, status):
    assert client.post("/review?suffix=.json", content=raw).status_code == status


def test_require_local_origin(client):
    assert client.post("/review?suffix=.yml", headers={"Origin": "https://example.invalid"},
                       content="{}").status_code == 403

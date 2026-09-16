def test_health_ok(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"


def test_model_status_shape(client):
    resp = client.get("/api/model/status")
    assert resp.status_code == 200
    body = resp.json()
    assert "installed" in body
    assert "loaded" in body
    assert isinstance(body["class_names"], list)


def test_root(client):
    resp = client.get("/api")
    assert resp.status_code == 200
    assert resp.json()["name"] == "InspectEdge"

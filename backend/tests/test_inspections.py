import io

from app.services.inference import engine


def test_reject_invalid_extension(client):
    resp = client.post(
        "/api/inspect/image",
        files={"file": ("notanimage.txt", io.BytesIO(b"hello world"), "text/plain")},
    )
    assert resp.status_code == 400


def test_reject_corrupt_image_bytes(client):
    resp = client.post(
        "/api/inspect/image",
        files={"file": ("broken.jpg", io.BytesIO(b"not really a jpeg"), "image/jpeg")},
    )
    assert resp.status_code == 422


def test_reject_oversized_file(client):
    client.patch("/api/settings", json={"max_upload_size_mb": 1})
    big = b"0" * (2 * 1024 * 1024)
    resp = client.post(
        "/api/inspect/image",
        files={"file": ("big.jpg", io.BytesIO(big), "image/jpeg")},
    )
    assert resp.status_code == 400
    client.patch("/api/settings", json={"max_upload_size_mb": 15})


def test_valid_image_inspection_full_flow(client, sample_image_bytes):
    resp = client.post(
        "/api/inspect/image",
        files={"file": ("part.jpg", io.BytesIO(sample_image_bytes), "image/jpeg")},
        data={"product_type": "test-widget"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["decision"] in {"PASS", "REVIEW", "REJECT"}
    assert body["status"] == "completed"
    assert body["product_type"] == "test-widget"
    assert body["original_image_url"].endswith("/image/original")
    if engine.available:
        assert body["model_is_demo"] is True  # demo COCO model in this test env
        assert body["annotated_image_url"] is not None
    else:
        assert body["decision"] == "REVIEW"
        assert body["annotated_image_url"] is None

    inspection_id = body["id"]

    get_resp = client.get(f"/api/inspections/{inspection_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == inspection_id

    img_resp = client.get(f"/api/inspections/{inspection_id}/image/original")
    assert img_resp.status_code == 200

    list_resp = client.get("/api/inspections")
    assert list_resp.status_code == 200
    listed = list_resp.json()
    assert listed["total"] >= 1
    assert any(item["id"] == inspection_id for item in listed["items"])

    notes_resp = client.patch(f"/api/inspections/{inspection_id}/notes", json={"notes": "looks fine"})
    assert notes_resp.status_code == 200
    assert notes_resp.json()["notes"] == "looks fine"

    del_resp = client.delete(f"/api/inspections/{inspection_id}")
    assert del_resp.status_code == 204

    missing_resp = client.get(f"/api/inspections/{inspection_id}")
    assert missing_resp.status_code == 404


def test_get_nonexistent_inspection_404(client):
    resp = client.get("/api/inspections/does-not-exist")
    assert resp.status_code == 404


def test_inspection_list_filter_by_decision(client, sample_image_bytes):
    client.post(
        "/api/inspect/image",
        files={"file": ("part.jpg", io.BytesIO(sample_image_bytes), "image/jpeg")},
    )
    resp = client.get("/api/inspections", params={"decision": "REVIEW"})
    assert resp.status_code == 200
    for item in resp.json()["items"]:
        assert item["decision"] == "REVIEW"

import io


def test_analytics_summary_empty_state(client):
    resp = client.get("/api/analytics/summary")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total_inspections"] == 0
    assert body["pass_count"] == 0
    assert body["defect_rate"] == 0.0


def test_analytics_reflects_created_inspection(client, sample_image_bytes):
    client.post(
        "/api/inspect/image",
        files={"file": ("part.jpg", io.BytesIO(sample_image_bytes), "image/jpeg")},
    )
    resp = client.get("/api/analytics/summary")
    body = resp.json()
    assert body["total_inspections"] == 1
    assert body["pass_count"] + body["review_count"] + body["reject_count"] + body["error_count"] == 1

    defects_resp = client.get("/api/analytics/defects")
    assert defects_resp.status_code == 200
    assert "by_class" in defects_resp.json()

    trends_resp = client.get("/api/analytics/trends")
    assert trends_resp.status_code == 200
    assert "points" in trends_resp.json()


def test_reports_csv_contains_header_and_row(client, sample_image_bytes):
    client.post(
        "/api/inspect/image",
        files={"file": ("part.jpg", io.BytesIO(sample_image_bytes), "image/jpeg")},
    )
    resp = client.get("/api/reports/inspections.csv")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/csv")
    text = resp.text
    assert "id,created_at" in text.splitlines()[0]
    assert len(text.splitlines()) >= 2


def test_settings_get_and_patch(client):
    resp = client.get("/api/settings")
    assert resp.status_code == 200
    original = resp.json()["confidence_threshold"]

    patch_resp = client.patch("/api/settings", json={"confidence_threshold": 0.55})
    assert patch_resp.status_code == 200
    assert patch_resp.json()["confidence_threshold"] == 0.55

    # restore
    client.patch("/api/settings", json={"confidence_threshold": original})


def test_settings_rejects_invalid_threshold(client):
    resp = client.patch("/api/settings", json={"confidence_threshold": 5.0})
    assert resp.status_code == 422

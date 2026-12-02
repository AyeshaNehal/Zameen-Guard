"""End-to-end API tests covering the complete Zameen-Guard golden path."""

from pathlib import Path
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_seeded_demo_cases_produce_expected_verdicts():
    reset_resp = client.post("/api/demo/reset")
    assert reset_resp.status_code == 200
    payload = reset_resp.json()
    assert payload["reset"] is True

    by_slug = {c["slug"]: c for c in payload["cases"]}
    assert by_slug["clean"]["verdict"] == "proceed"
    assert by_slug["clean"]["score"] >= 90

    assert by_slug["double_sale"]["verdict"] == "do_not_pay"
    assert by_slug["double_sale"]["score"] < 50

    assert by_slug["dead_seller"]["verdict"] == "do_not_pay"
    assert by_slug["dead_seller"]["score"] < 50

    # Verify double_sale has R3 double sale, R2 area mismatch, R7 cross-case, and Evidence bboxes
    ds = client.get("/api/cases/case-sample-double-sale").json()
    rules_fired = {f["rule"] for f in ds["findings"] if f["severity"] in ("critical", "major")}
    assert {"R1", "R2", "R3", "R7"}.issubset(rules_fired)
    assert len(ds["fraud_hypotheses"]) >= 2
    assert any(
        ev.get("bbox") is not None
        for f in ds["findings"]
        for ev in f.get("evidence", [])
    )

    # Verify trace exists
    trace = client.get("/api/traces/case-sample-double-sale").json()
    assert len(trace["steps"]) == 5

    # Verify PDF report downloads cleanly
    pdf_resp = client.get("/api/cases/case-sample-double-sale/report?language=en")
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF")

    # Verify audio & Urdu transcript work
    audio_resp = client.get("/api/cases/case-sample-double-sale/audio?language=ur")
    assert audio_resp.status_code == 200
    assert len(audio_resp.content) > 100

    tr_resp = client.get("/api/cases/case-sample-double-sale/transcript?language=ur")
    assert tr_resp.status_code == 200
    assert "اعتماد اسکور" in tr_resp.json()["transcript"]


def test_full_create_upload_confirm_analyze_golden_path():
    create_resp = client.post(
        "/api/cases",
        json={
            "district": "Lahore",
            "mauza": "Chak Shahzad",
            "khewat": "104",
            "khasra": "412/1",
            "language": "en",
        },
    )
    assert create_resp.status_code == 201
    case_id = create_resp.json()["case_id"]

    sample_dir = Path("data/cases/clean")
    for doc_type, fname in (
        ("fard", "fard_clean.png"),
        ("registry", "registry_clean.png"),
        ("cnic", "cnic_clean.png"),
    ):
        img_bytes = (sample_dir / fname).read_bytes()
        up = client.post(
            f"/api/cases/{case_id}/documents",
            data={"doc_type": doc_type},
            files={"file": (fname, img_bytes, "image/png")},
        )
        assert up.status_code == 200
        doc = up.json()
        assert doc["type"] == doc_type
        assert len(doc["extracted"]) >= 4

    # Confirm a field
    case_before = client.get(f"/api/cases/{case_id}").json()
    fard_doc_id = next(d["doc_id"] for d in case_before["documents"] if d["type"] == "fard")
    conf = client.post(
        f"/api/cases/{case_id}/confirm",
        json={"doc_id": fard_doc_id, "confirmed_fields": {"area": "10 marla"}},
    )
    assert conf.status_code == 200

    # Run SSE analyze stream
    sse_resp = client.post(f"/api/cases/{case_id}/analyze?stream=true")
    assert sse_resp.status_code == 200
    assert "skeptic_review" in sse_resp.text
    assert '"step": "complete"' in sse_resp.text

    # Verify final case result
    result = client.get(f"/api/cases/{case_id}").json()
    assert result["status"] == "done"
    assert result["score"] is not None

    # Clean up test case
    del_resp = client.delete(f"/api/cases/{case_id}")
    assert del_resp.status_code == 200

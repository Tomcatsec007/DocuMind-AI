from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.main import app
from backend.database import Base, get_db
import backend.upload as upload_module
import backend.processing as processing_module


@pytest.fixture()
def client(tmp_path, monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)
    def override_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()
    app.dependency_overrides[get_db] = override_db
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()
    monkeypatch.setattr(upload_module, "UPLOAD_DIR", upload_dir)
    monkeypatch.setattr(processing_module, "UPLOAD_DIR", upload_dir)
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def test_upload_process_result_and_keyword_search(client):
    sample = Path(__file__).resolve().parents[1] / "test_samples" / "invoice_1001.csv"
    with sample.open("rb") as stream:
        response = client.post("/documents/upload", files={"files": ("invoice_1001.csv", stream, "text/csv")})
    assert response.status_code == 200, response.text
    document_id = response.json()["documents"][0]["document_id"]
    processed = client.post(f"/documents/{document_id}/process")
    assert processed.status_code == 200, processed.text
    result = client.get(f"/documents/{document_id}/result")
    assert result.status_code == 200
    assert result.json()["invoice"]["invoice_number"] == "INV-1001"
    search = client.get("/invoices/search", params={"query": "ABC Supplies"})
    assert search.status_code == 200
    assert search.json()["total_results"] == 1
    events = client.get(f"/documents/{document_id}/events")
    assert events.status_code == 200
    assert len(events.json()["events"]) >= 2


def test_semantic_search_uses_local_embedding_endpoint(client, monkeypatch):
    sample = Path(__file__).resolve().parents[1] / "test_samples" / "invoice_1001.csv"
    with sample.open("rb") as stream:
        response = client.post("/documents/upload", files={"files": ("invoice_1001.csv", stream, "text/csv")})
    document_id = response.json()["documents"][0]["document_id"]
    assert client.post(f"/documents/{document_id}/process").status_code == 200
    monkeypatch.setattr(processing_module, "embed_text", lambda text: [1.0, 0.0, 0.0])
    response = client.get("/invoices/search/semantic", params={"query": "office supply invoice"})
    assert response.status_code == 200
    assert response.json()["search_type"] == "local_embedding_semantic"
    assert response.json()["total_results"] == 1


def test_pdf_processing_persists_extracted_text_and_method(client):
    sample = Path(__file__).resolve().parents[1] / "test_samples" / "invoice_3001.pdf"
    with sample.open("rb") as stream:
        response = client.post("/documents/upload", files={"files": ("invoice_3001.pdf", stream, "application/pdf")})
    document_id = response.json()["documents"][0]["document_id"]
    processed = client.post(f"/documents/{document_id}/process")
    assert processed.status_code == 200, processed.text
    result = client.get(f"/documents/{document_id}/result").json()
    assert result["invoice"]["invoice_number"] == "INV-3001"
    assert result["invoice"]["extraction_method"] in {"ollama_local", "rules_fallback", "rules"}
    events = client.get(f"/documents/{document_id}/events").json()["events"]
    assert any(event["event_type"] == "extraction_completed" for event in events)


def test_corrupt_pdf_transitions_to_failed_with_error(client):
    response = client.post("/documents/upload", files={"files": ("corrupt.pdf", b"not a pdf", "application/pdf")})
    assert response.status_code == 200
    document_id = response.json()["documents"][0]["document_id"]
    processed = client.post(f"/documents/{document_id}/process")
    assert processed.status_code == 500
    doc = client.get(f"/documents/{document_id}").json()
    assert doc["status"] == "failed"
    assert doc["processing_error"]


def test_manual_correction_revalidates_invoice(client):
    sample = Path(__file__).resolve().parents[1] / "test_samples" / "invoice_1001.csv"
    with sample.open("rb") as stream:
        response = client.post("/documents/upload", files={"files": ("invoice_1001.csv", stream, "text/csv")})
    document_id = response.json()["documents"][0]["document_id"]
    assert client.post(f"/documents/{document_id}/process").status_code == 200
    corrected = client.patch(f"/invoices/{document_id}/correct", json={"subtotal": 1000, "tax": 150, "total": 1150})
    assert corrected.status_code == 200, corrected.text
    assert corrected.json()["validation"]["status"] in {"passed", "review_required"}


def test_duplicate_invoice_is_flagged_and_review_can_be_saved(client):
    sample = Path(__file__).resolve().parents[1] / "test_samples" / "invoice_1001.csv"
    ids = []
    for filename in ("first.csv", "second.csv"):
        with sample.open("rb") as stream:
            response = client.post("/documents/upload", files={"files": (filename, stream, "text/csv")})
        ids.append(response.json()["documents"][0]["document_id"])
        processed = client.post(f"/documents/{ids[-1]}/process")
        assert processed.status_code == 200, processed.text
    second_result = client.get(f"/documents/{ids[1]}/result").json()
    assert second_result["invoice"]["duplicate_check"]["is_duplicate"] is True
    decision = client.post(f"/invoices/{ids[1]}/review", json={"decision":"confirmed_duplicate", "reviewer":"QA Reviewer", "notes":"Matched invoice number and supplier."})
    assert decision.status_code == 200, decision.text
    history = client.get("/invoice-reviews")
    assert history.status_code == 200
    assert history.json()["total_reviews"] == 1

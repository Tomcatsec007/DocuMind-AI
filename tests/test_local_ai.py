import json
from backend.ai import local_ollama


def test_local_model_defaults_are_local(monkeypatch):
    monkeypatch.delenv("OLLAMA_URL", raising=False)
    assert local_ollama.OLLAMA_URL.startswith("http://127.0.0.1")


def test_local_extraction_never_invents_missing_fields(monkeypatch):
    def fake_post(path, payload, timeout=120):
        return {"response": json.dumps({"invoice_number": "A-1", "supplier": "Example"})}
    monkeypatch.setattr(local_ollama, "_post", fake_post)
    result = local_ollama.extract_invoice_with_ollama("Invoice Number: A-1")
    assert result["invoice_number"] == "A-1"
    assert result["subtotal"] is None
    assert result["line_items"] == []

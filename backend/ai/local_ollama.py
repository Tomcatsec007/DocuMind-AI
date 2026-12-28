"""Optional local Ollama extraction and embedding integration.

No cloud API is used. When Ollama is unavailable, callers should explicitly
fall back to deterministic extraction and report the method used.
"""
from __future__ import annotations
import json
import os
import urllib.request
import urllib.error
from typing import Any

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b")
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")

SCHEMA = {
    "type": "object",
    "properties": {
        "invoice_number": {"type": ["string", "null"]},
        "invoice_date": {"type": ["string", "null"]},
        "supplier": {"type": ["string", "null"]},
        "customer": {"type": ["string", "null"]},
        "subtotal": {"type": ["number", "null"]},
        "tax": {"type": ["number", "null"]},
        "total": {"type": ["number", "null"]},
        "currency": {"type": ["string", "null"]},
        "line_items": {"type": "array", "items": {"type": "object", "properties": {
            "description": {"type": ["string", "null"]},
            "quantity": {"type": ["number", "null"]},
            "unit_price": {"type": ["number", "null"]}
        }, "required": ["description", "quantity", "unit_price"]}}
    },
    "required": ["invoice_number", "invoice_date", "supplier", "customer", "subtotal", "tax", "total", "currency", "line_items"]
}


def _post(path: str, payload: dict, timeout: int = 120) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(f"{OLLAMA_URL}{path}", data=data, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Local Ollama service unavailable or returned invalid data: {exc}") from exc


def extract_invoice_with_ollama(text: str) -> dict:
    if not text or not text.strip():
        raise ValueError("Cannot extract invoice fields from empty text.")
    prompt = (
        "Extract only information explicitly present in this invoice text. "
        "Never infer or invent missing values; use null. Return line_items as an array. "
        "Numbers must be numeric, not strings. Invoice text follows:\n\n" + text[:24000]
    )
    result = _post("/api/generate", {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "format": SCHEMA,
        "options": {"temperature": 0}
    })
    raw = result.get("response", "")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError("Ollama did not return valid JSON.") from exc
    for key in ("invoice_number", "invoice_date", "supplier", "customer", "subtotal", "tax", "total", "currency"):
        data.setdefault(key, None)
    data.setdefault("line_items", [])
    if not isinstance(data["line_items"], list):
        data["line_items"] = []
    return data


def embed_text(text: str) -> list[float]:
    """Create a local embedding using Ollama's embedding endpoint."""
    try:
        result = _post("/api/embed", {"model": OLLAMA_EMBED_MODEL, "input": text[:8000]}, timeout=60)
        vectors = result.get("embeddings") or []
        if vectors and isinstance(vectors[0], list):
            return vectors[0]
    except RuntimeError:
        # Compatibility with older Ollama releases.
        result = _post("/api/embeddings", {"model": OLLAMA_EMBED_MODEL, "prompt": text[:8000]}, timeout=60)
        vector = result.get("embedding")
        if isinstance(vector, list):
            return vector
        raise RuntimeError("Ollama returned no embedding vector.")
    raise RuntimeError("Ollama returned no embedding vector.")


def ollama_available() -> bool:
    try:
        req = urllib.request.Request(f"{OLLAMA_URL}/api/tags")
        with urllib.request.urlopen(req, timeout=2) as response:
            return response.status == 200
    except Exception:
        return False

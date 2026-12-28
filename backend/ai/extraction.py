"""Extraction orchestration: local Ollama first when configured, rules fallback."""
import os
from backend.ai.local_ollama import extract_invoice_with_ollama
from backend.extractors.pdf_invoice_parser import parse_pdf_invoice


def extract_invoice(text: str) -> tuple[dict, str, str | None]:
    mode = os.getenv("EXTRACTION_MODE", "local").lower()
    if mode in {"local", "ollama", "auto"}:
        try:
            return extract_invoice_with_ollama(text), "ollama_local", None
        except Exception as exc:
            if mode in {"local", "auto", "ollama"}:
                return parse_pdf_invoice(text), "rules_fallback", str(exc)
    return parse_pdf_invoice(text), "rules", None

# Runtime AI Prompt Disclosure

The following prompt template is used by the optional local Ollama extraction integration in `backend/ai/local_ollama.py`. The model is constrained by a JSON schema in code.

```text
Extract only information explicitly present in this invoice text.
Never infer or invent missing values; use null. Return line_items as an array.
Numbers must be numeric, not strings. Invoice text follows:

{invoice_text_truncated_to_24000_characters}
```

Model settings: temperature `0`; JSON schema output is requested. The schema contains invoice number, invoice date, supplier, customer, subtotal, tax, total, currency and line items (description, quantity, unit price).

If Ollama is unavailable or its response cannot be parsed as JSON, the application uses the deterministic invoice parser and records `rules_fallback`. Structured CSV and Excel data bypass the generative model and use deterministic parsers.

Semantic search uses the local embedding model configured by `OLLAMA_EMBED_MODEL`; it does not use a natural-language generation prompt.

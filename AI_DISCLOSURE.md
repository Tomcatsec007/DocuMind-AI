# AI-Assisted Development and Runtime AI Disclosure

## Development assistance

AI-assisted tools, including ChatGPT, were used during development to help reason about architecture, review code, draft and refine implementation, troubleshoot errors, create tests, and prepare documentation. The developer reviewed, integrated and tested the resulting code. This disclosure is provided so the assessment reviewer can distinguish development assistance from runtime model behavior.

## Runtime AI behavior

- Structured CSV and Excel extraction is deterministic and uses pandas-based parsing; it does not call a generative model.
- PDF/image extraction first uses PyMuPDF/Tesseract to obtain text. If a local Ollama model is configured and available, the text can be sent to that local model for JSON field extraction.
- The default local extraction model is `qwen2.5:1.5b` (configurable through `OLLAMA_MODEL`).
- If the model is unavailable, times out or returns invalid JSON, deterministic parsing is used and the stored extraction method is `rules_fallback`.
- Local semantic search uses Ollama embeddings, default model `nomic-embed-text`. It is optional and returns HTTP 503 if the local embedding service is unavailable.
- No external/cloud AI provider is required or called by this implementation.

## Human oversight

Extracted values are independently checked by financial validation rules. Missing values remain null rather than being invented. Potential duplicates and validation warnings are surfaced for human review. Users can correct invoice fields and trigger revalidation.

## Limitations

Local model output is not guaranteed to be correct. OCR and extraction errors remain possible. Human verification is required before using extracted financial data in business decisions.

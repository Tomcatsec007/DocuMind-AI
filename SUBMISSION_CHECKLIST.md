# Care Guide Assessment — Submission Checklist

## Required items from the assessment email/task

- [ ] Git repository URL: https://github.com/Tomcatsec007/DocuMind-AI
- [ ] Updated CV/Resume (PDF)
- [ ] Portfolio/relevant work sample: DocuMind AI repository
- [ ] One academic and one professional reference (official email addresses; obtain consent first)
- [ ] Recorded walkthrough video of the working application
- [ ] README/setup instructions, architecture, database schema and evaluation report
- [ ] AI-assisted development disclosure and runtime prompt disclosure

## Suggested 3–4 minute walkthrough

1. Introduce DocuMind AI and explain the business problem (15–20 sec).
2. Show dashboard and backend health (15 sec).
3. Upload `test_samples/invoice_1001.csv`; process and show extracted invoice values (30–40 sec).
4. Upload `test_samples/invoice_3001.pdf`; show PDF extraction and validation (30–40 sec).
5. Show `test_samples/invoice_4001.png` OCR processing (30 sec).
6. Demonstrate correction and revalidation (30 sec).
7. Show duplicate review and keyword search (30–40 sec).
8. If Ollama is configured, demonstrate local semantic search; otherwise explain that it is an optional local-model capability and show the health endpoint (20 sec).
9. Briefly show GitHub repository and conclude (10 sec).

## Recording on Windows

- Start backend and frontend in separate terminals.
- Open the app at `http://localhost:5173`.
- Press `Win + Alt + R` to start/stop Xbox Game Bar screen recording.
- Confirm microphone capture before recording. Keep the video clear and concise; do not show passwords, `.env`, tokens, real customer data or private email contents.
- Windows Game Bar typically saves recordings in `Videos\Captures`.

## Before submission

- [ ] Run `pytest -q` and save the output.
- [ ] Run `python evaluation/run_benchmark.py` and retain `evaluation/benchmark_results.json`.
- [ ] In `frontend`, run `npm ci` then `npm run build` and verify it completes successfully.
- [ ] Run the app locally and test CSV, XLSX, PDF and OCR image workflows.
- [ ] If demonstrating semantic search, verify Ollama and `nomic-embed-text` are running first.
- [ ] Ensure Git working tree is clean and push the final commit.
- [ ] Complete the Care Guide Google Form before the stated deadline.

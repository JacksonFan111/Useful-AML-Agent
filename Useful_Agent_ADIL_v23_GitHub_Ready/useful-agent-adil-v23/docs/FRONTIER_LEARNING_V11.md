# ADIL v1.1 — Frontier-model-driven learning

## Why this change
The v0.9 learning lab admitted only small documents and recognised template aliases. A real-world PDF and workbook failed raw ingestion, and extracted text yielded zero new claims. The new independent `/frontier` lab removes the template dependency at the proposal boundary, while preserving existing routes.

## Workflow
1. Select a domain, jurisdiction and learning objective. Choose source files and source categories (unverified labels).
2. Inspect original files locally. PDF pages and actual XLSX cells receive stable locators. The system indexes stored values, separates text from cached values, and never evaluates spreadsheet formulas. Limits are 12 MiB combined, five files, 100 PDF pages per file, 32 MiB workbook expansion, 30,000 populated cells, 2 million extracted characters per file. Scanned pages need a future OCR path.
3. Live mode is opt-in twice: deployment environment and explicit UI consent. Set `ADIL_MODEL` to a model available on your approved OpenAI endpoint. Only text excerpts are sent, not the workbook binaries. Text can still contain confidential information; use synthetic or authorised, appropriately redacted documents. A maximum of 16 batches, about 28,000 JSON characters each, 4,000 output tokens per call, 60-second request timeout, and no automatic retry. Oversized scope is rejected, not silently truncated. `store=False` is not a guarantee of zero provider retention.
4. Model returns Pydantic `Claim` objects (definition, rule, exception, procedure, mapping, judgment, observation, open question). Claims contain applicability, proposed owner role and cited excerpts. No tools or actions are exposed in this extraction pass.
5. Deterministic verifier checks that each citation locator resolves to the original source and its whitespace-normalised excerpt is contained there, attaches the original SHA-256, and rejects unsupported citation references. This proves source traceability, not entailment, policy correctness, source authority or domain appropriateness. All outputs remain drafts. No automatic promotion into the v0.9 registry.
6. Export candidate JSON for independent review. Future integration must add semantic entailment and conflict checking, independent evaluation against labelled tasks, reviewer authentication, versioned publication and task execution. The existing v0.9 preview release path does not publish these new candidates.

## Run on Windows
From the repository root run `start.cmd`. Open `http://127.0.0.1:4567/frontier`.
The old workspace and all v0.9 routes remain accessible. Inspect mode works without model credentials. Replay mode accepts a JSON array of previously produced Claim objects; it checks citations and does not generate new knowledge. An example input is provided under `examples/frontier/`.

For live learning, stop the server and run:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-frontier-live.txt
$env:ADIL_ENABLE_LIVE_MODEL = '1'
$env:ADIL_MODEL = 'YOUR_APPROVED_MODEL_ID'
$secure = Read-Host 'OpenAI API key' -AsSecureString
$env:OPENAI_API_KEY = [System.Net.NetworkCredential]::new('', $secure).Password
.\start.cmd
```

Live adapter uses OpenAI Responses structured outputs (`client.responses.parse`, `text_format=Claims`); actual provider execution has not been tested. No key or external document submission occurred during the build. Never expose this localhost lab directly to the internet.

## Evaluation and limits
12 targeted tests were run; see `v11-targeted-test-results.txt`. The private real-file replay used the original PDF and spreadsheet, historical assistant-generated proposals, and FastAPI TestClient. Aggregate metrics in `real_document_replay_metrics.json`; no customer documents, excerpts or candidate content are included in this release. The actual replay is not a new live model run, and the elapsed time excludes model calls. No independent regulatory or semantic evaluation has been performed.

Next evaluation: identical tasks and corpus across direct frontier model, retrieval, and ADIL; measure evidence entailment, task success, cross-domain contamination, appropriate abstention, analyst correction time, cost and latency. Use an independently labelled holdout and compare only equivalent tool permissions. Keep policy and observations separate. A verified historical decision cannot grant authority to a future case.

## References
Anthropic (2024) *Building effective agents*. Available at: https://www.anthropic.com/research/building-effective-agents (Accessed: 10 December 2026).
OpenAI (n.d.) *Structured model outputs*. Available at: https://developers.openai.com/api/docs/guides/structured-outputs (Accessed: 10 December 2026).

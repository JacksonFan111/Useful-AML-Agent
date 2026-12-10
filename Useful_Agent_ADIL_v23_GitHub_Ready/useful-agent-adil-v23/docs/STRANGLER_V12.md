# ADIL v1.2 — Strangler edition

## Purpose
An evidence-first, read-only migration assistant for fragile reporting workflows. The RBNZ example is a **single workbook validation slice**, not a BizTalk/VMware replacement or a production migration. Keep the old system authoritative. No live traffic interception or write path exists in this release.

## Start
Windows: `start.cmd`; then open http://127.0.0.1:4567/shadow. On Linux/macOS: `python -m venv .venv`, activate the environment, `pip install -r requirements.txt`, `python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 4567`. Old routes are preserved. Select a PDF, XLSX, target sheet and column. Inspect mode runs offline. For the private experiment choose `Summary validation`, `E`. The original files and replay knowledge are NOT included in this distributable package. Do not use private company data without authority.

## Implementation
- `frontier.py`: bounded evidence ingestion; optional index of uncached and shared formulas.
- `shadow.py`: fixed prompt-chain-style workflow, route to reporting only, bounded recursive formula subset, Decimal arithmetic, comparison against legacy cache. Outputs never written to original files. Formula dependencies are recalculated rather than using their caches. Empty cells are treated as zero; text/boolean references in SUM ranges are ignored; other types, errors, unsupported formulas, cycles, external references and resource limits block the slice. Shared relative references translated with absolute reference preservation. Tolerance `1e-8` absolute is a numerical comparison criterion, not a reporting materiality policy. This is not an exhaustive Excel engine (including array/spill/volatile and implicit-coercion semantics). Do not infer workbook correctness from parity.
- `claude_adapter.py`: optional direct Anthropic Messages API with a single forced schema-returning tool per batch. No executable tool or write permission. A call is rejected if the result is incomplete or invalid. No model response can change the calculator. At most 16 batches, max 4000 output tokens per call. All claims require semantic review; evidence matching is not entailment. Model routing and autonomous loops are not necessary for this slice.
- `shadow_queue.py`: aggregate-only idempotent review inbox (SQLite, source/claim/input identity hash). Repeated identical input reuses the review record; review note and name are retained, no document data. Token-protected local acknowledgement or request for changes; no promotion function. Reviewer identity self-asserted; local single-user demo, not authentication.
- `frontend/offline/shadow.html`: simple upload, comparison, private JSON export, human review. Local API `/api/shadow/run`, `/api/shadow/reviews`. Prior local MCP workflow is preserved. New shadow pipeline is direct Python, not MCP transport; optional read-only MCP wrapper separately exposed. The old canvas is still accessible at `/studio` but not required by the new flow.

## Anthropic live model (optional, not tested against service)
`pip install -r requirements-claude-live.txt` in the active environment. Set `ADIL_ENABLE_LIVE_MODEL=1`, `ADIL_CLAUDE_MODEL` to a model available in your account, `ANTHROPIC_API_KEY` securely. Select Claude mode and consent to sending authorised document prose externally. No files, cached numeric cells or formulas are sent by the model adapter, although prose can contain confidential information. Default Inspect and Replay make no API calls. API keys are not bundled. This environment had no Anthropic SDK/API credentials.

## Review
Set `ADIL_REVIEW_TOKEN` to a locally generated secret before starting. Review actions only record acknowledgement or a request for changes, including for mismatched runs. No production write can result. Do not enter private information in notes. Local deployment only, no tenant security or enterprise RBAC.

## Reproduction
`pip install -r requirements-dev.txt`
`python -m pytest -q tests/test_shadow_v12.py tests/test_frontier_v10.py`
`python scripts/reproduce_shadow.py "path/to/guide.pdf" "path/to/workbook.xlsx" --historical-proposals "path/to/ADIL_RBNZ_Draft_Knowledge_and_Evaluation.json"`
Omit historical proposals for inspect mode. For a different workbook specify `--sheet`, `--column`, and `--mutate-cell` matching a numeric cached formula in the target slice. The reproduction script is a real HTTP TestClient run with one in-memory corruption of a legacy cache; original bytes are checked unchanged. Results for the historical files in `docs/v12-real-shadow-metrics.json`.

## Evaluation and promotion roadmap
2026-12-11 experiment: 18 PDF pages, 19 XLSX sheets, 2,755 formula cells; 128 target calculations independently recalculated from the same workbook's stored inputs/formulas. All 128 matched cached outputs within 1e-8, seven nonzero results still need review. Mutation of one cached result by +1 detected exactly one mismatch and blocked parity. Prior assistant-generated knowledge replay: 10 proposals/18 citations accepted, not new live learning. 237 distinct tests passed in three separate runs (138 + 57 + 42); browser with real local HTTP bridge passed, direct Chromium navigation blocked by environment. No independent domain expert labels, no live Claude calls, no live middleware, no migration performed, no external system writes. Do not claim zero downtime or zero data corruption based on this test.

Before production: model benchmark vs direct prompting, held-out workbooks/periods, independent business approval and security review, full source snapshot lineage, authenticated tenancy, durable message queue, transaction/outbox/idempotency semantics, dual-run on real traffic, canary routing, signed release/rollback, SLOs. Add those only when pilot evidence warrants them.

## References
Anthropic (2024) 'Building effective agents', 19 December. https://www.anthropic.com/research/building-effective-agents (accessed 11 December 2026). The page notes its tooling discussion has evolved; apply the patterns, not historic model names.
Anthropic (n.d.) 'Create a Message'. https://platform.claude.com/docs/en/api/python/messages/create (accessed 11 December 2026).
Fowler, M. (2024) 'Strangler Fig'. https://martinfowler.com/bliki/StranglerFigApplication.html (accessed 11 December 2026).
Microsoft (n.d.) 'Strangler Fig pattern'. https://learn.microsoft.com/en-us/azure/architecture/patterns/strangler-fig (accessed 11 December 2026).
Model Context Protocol (2025) 'Architecture', specification 2025-11-25. https://modelcontextprotocol.io/specification/2025-11-25/architecture (accessed 11 December 2026).

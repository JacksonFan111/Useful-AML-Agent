# ADIL v0.9 | YC submission prototype

A Python-first, local, synthetic-only product prototype. Six domains share a versioned tool contract, FastAPI, a visual React workflow editor, SQLite, MCP, a content-addressed run journal and a separately approved **synthetic preview release**. No Ruby, Node.js or model key is required for the bundled UI. Do not connect real financial records or expose this demo publicly.

## Start here: Learn, Work, Improve

Open **http://127.0.0.1:4567/learn** after startup to upload a fictional document, compile a cited draft, compare shadow cases and evaluate a correction. Try `/expertise` for learning and judgment; `/` for the one-click investigation; `/studio` for the advanced canvas. See **[FINAL_RELEASE.md](docs/FINAL_RELEASE.md)** for exact release scope, tests, safety limits and demo script.

## Windows quick start

Extract the ZIP. Open PowerShell in `adil-platform`:

```powershell
py -3 --version
.\start.cmd
```

Open http://127.0.0.1:4567. Install Python 3.11/3.12 if `py` is absent. The script installs core Python packages; internet is needed on the first installation unless packages are already available. For the optional local reviewer action, set your own temporary secret before starting the server:

```powershell
$env:ADIL_REVIEW_TOKEN = [guid]::NewGuid().ToString('N')
$env:ADIL_REVIEW_TOKEN   # copy for the local demo only
.\start.cmd
```

Do not share that token. It is not an enterprise identity system. Manual start: `py -3 -m venv .venv`, `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`, `.\.venv\Scripts\python.exe -m uvicorn apps.api.main:app --host 127.0.0.1 --port 4567`. Linux/macOS: use `python3` and `.venv/bin/python`, set `ADIL_REVIEW_TOKEN` with `export`. Existing local DB files are upgraded by additive table creation; start with a fresh DB for the demo if preferred (`ADIL_DB`).

## First result (no workflow editing required)

1. Open http://127.0.0.1:4567. AML is selected by default (or choose another domain).
2. Keep the ready-made synthetic example and click **Run investigation**. The actual ten-node MCP workflow executes; the guided report compares matching evidence before and after the candidate mapping.
3. Inspect cited definitions and execution steps. Matching a label is not verification; the result always requires human review.
4. Optionally choose **Should match** or **Should not match**. This saves the synthetic label and expectation as draft evaluation feedback, never changes rules. View the JSON export; a steward must independently review it before using it in an evaluation corpus.
5. Try your own fictional evidence label and text. Text is not persisted by the guided façade; do not paste real customer data. Unknown labels produce an actionable mapping gap. The source corpus remains the approved synthetic manifest, not your pasted evidence.
6. For technical users, click **Advanced studio** (`/studio`) to use the original workflow canvas, source inventory, release and journal.

## Advanced end-to-end demonstration

1. Choose AML. Run the default graph in Workflow Studio. Select a node to inspect its actual MCP output. Drag nodes, connect typed handles, save and reload. All six templates work.
2. Open Domain Studio. Inspect what/where/when/how/how much/who in the source inventory. The steward is a role placeholder, not an actual person. Run the factory if no candidate exists.
3. Select a ready candidate, enter reviewer name, reason, and local token. Click **Publish synthetic preview**. The shadow case changes from zero matching records to one. It remains insufficient evidence; no real case is approved and no base package is altered.
4. Enter the token and click **Rollback to baseline**. The shadow case returns to zero; the release record and pointer history remain.
5. Open Execution Journal. Select a run and inspect graph, node trace or result artifacts. Journals can identify interrupted/running work; no automatic replay is implemented.
6. The separate Investigation workspace retains v0.5 demo cases and approvals. Caller-supplied verification flags are not independent identity verification. `/docs` provides OpenAPI.

## Reproduce validation

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q tests/test_python_v05.py tests/test_kernel_v06.py tests/test_guided_v07.py
```

Historical v0.6 execution: 121 tests. See `docs/test-results-v07.txt` for the current suite and `docs/browser-results-v07.txt` for guided browser checks. Test logs in `docs/test-results-v06.txt`. Browser: `python tests/canvas_python_test.py` with Playwright and Chromium (`CHROMIUM_PATH`). `ADIL_BROWSER_IN_MEMORY=1` uses a component bridge to the running API. That mode was tested; direct navigation not verified in the build environment. `docs/browser-results-v06.txt` records the result. `legacy-v04/` is the historical Ruby baseline, not a runtime dependency.

## Module map

| File | Responsibility |
|---|---|
| `adil/guided.py` | Outcome-first façade, baseline/candidate comparison, draft label feedback |
| `frontend/offline/guided.*` | Dependency-free guided user interface; existing React studio retained at `/studio` |
| `adil/kernel.py` | Tool ABI and explicit pluggy contract registration; structural validation |
| `adil/catalog.py` | Shared visual node catalogue and built-in tool contracts |
| `adil/harness.py` | Graph compile/schedule, branch/merge, local transport and journal checkpoints |
| `adil/tools.py` | Scoped MCP dispatch, source re-ingestion, candidate and review-packet verification |
| `adil/mcp_server.py` | Local stdio JSON-RPC subset |
| `adil/core.py` | Domain definitions, case validation, ingestion, evaluation, persistent corpus |
| `adil/documents.py` | Native bounded parsers, optional Docling |
| `adil/journal.py` | Append-only application journal, SHA-256 artifacts |
| `adil/releases.py` | Local-token review, fresh source comparison, atomic preview pointer, rollback |
| `adil/sources.py` | Read-only source/owner/freshness inventory |
| `apps/api/main.py` | FastAPI route layer |
| `frontend/src/App.jsx`, `frontend/offline/` | Actual tested React fallback; domain and journal studios |
| `frontend/modern/` | Optional React Flow editor source; not feature-parity or build-verified |

## Integration choices

Core uses Python, FastAPI, Pydantic, pluggy, native parsers, SQLite and pytest. React fallback is vendored; modern TypeScript/React Flow build requires npm. Optional official MCP v1 and Docling/OpenAI SDK adapters were carried forward, not executed. No official MCP v2 migration, live model, PostgreSQL/pgvector runtime, Temporal, LangGraph, Langfuse, hardened sandbox, or enterprise authentication is claimed. See `docs/UPSTREAM_REVIEW_V06.md` for adoption decisions. Docker Compose is supplied from v0.5, not run here. If using it for reviewer preview, explicitly pass `ADIL_REVIEW_TOKEN` securely to the container environment; default has release disabled.

## Limits

Synthetic controlled-language reasoning, no live model. The release pointer applies only to `/api/releases/{domain}/preview`, not operational case execution. Reviewer token is a local shared secret; named identity is self-asserted. Journal integrity is checked using hashes, not signatures or an external append-only anchor. Source changes are rechecked before publication and at preview; the trusted filesystem is not locked or snapshotted atomically during approval. SQLite is single-host persistence, no job recovery or queue. No production RBAC, tenancy, data residency, independent regulatory validation, or customer traction. Keep localhost binding. See `docs/INTERNALS_V06.md`.

## v0.8 — Learn & judge
Run `start.cmd` as before. Open http://127.0.0.1:4567/expertise (or use Learn & judge in the guided workspace). Select one of six domains and five synthetic situations; run to see scoped sources, internal/external learning events, documented decision authority, conflicts, and advisory next actions. This is a deterministic synthetic snapshot lab, not an external research connector, autonomous learning system, employee profiling tool or production access-control system. See `docs/INTERNALS_V08.md`.

New tests: `python -m pytest -q tests/test_expertise_v08.py`.

## v1.2 — Strangler edition (recommended starting point)
Start as before, then open **http://127.0.0.1:4567/shadow**. This is a read-only, evidence-first migration preview, based on Anthropic's composable agent patterns and Fowler's Strangler Fig approach. Select a PDF and XLSX, then compare a specified formula column against the workbook's cached results. The prior domain/visual studios remain available. Read [STRANGLER_V12.md](docs/STRANGLER_V12.md) for reproduction, architecture, results, optional Claude configuration, reviewer token and limitations. Actual historical source files and business claims are intentionally excluded. Optional `python -m adil.shadow_mcp` exposes an aggregate-only calculation tool with the official MCP SDK (not installed or transport-verified here).

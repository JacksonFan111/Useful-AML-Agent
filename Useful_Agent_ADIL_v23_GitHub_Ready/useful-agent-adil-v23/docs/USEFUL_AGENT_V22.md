# Useful Agent 2.2 — Verification, memory and changesets

## What changed

This release applies the three Anthropic engineering reports (October–November 2026) to the existing ADIL native reporting application. No Rust rewrite or replacement for Git is required for this local workload.

* `adil/verification.py` checks a pinned, authored fixture oracle at semantic checkpoints. It reports the first structural difference and groups failure fingerprints without values. The 4 inner and 6 outer cases are local fixtures, not production traffic or an independently labelled test set. `native.execute(..., persist=False)` performs no result write for these cases.
* `adil/memory_v22.py` consolidates stored citation-verified claims and task feedback into immutable notes. The notes are advisory, and feedback is not a factual rule. It maintains an active index, bounded task context, source record linkage, content hashes, and append-only publish/withdraw changesets. A shared reviewer token and current head are required. The fixed runtime verification gate is not semantic validation of a note. Concurrent writes are serialised by SQLite; stale expected heads produce HTTP 409.
* `/memory` is the Memory Studio. `/api/memory/sources`, `/api/memory/consolidate`, `/api/memory/state`, `/api/memory/change`, `/api/memory/context`, `/api/memory/audit`, `/api/memory/notes/{key}`, `/api/memory/changesets/{key}`, `/api/verify` expose the local service. Evidence details are fetched on demand. The existing `/` native workflow is preserved.
* `/api/build` accepts `use_reviewed_memory` (default false). The optional Claude call receives bounded advisory context only when the operator explicitly authorises external processing. This path has a mocked-provider test, not a live provider experiment.

## Run on Windows

Extract the archive, open PowerShell in the `useful-agent-adil-platform` directory and run:

```powershell
$env:ADIL_REVIEW_TOKEN = [guid]::NewGuid().ToString('N')
$env:ADIL_REVIEW_TOKEN
.\start.cmd
```

Open http://127.0.0.1:4567/memory. Select **Create synthetic learning + experience**, **Create candidate notes**, **Run checks**, review a note and provide your reviewer identity, rationale and token. Publish, assemble context, audit the history and withdraw. No API key is required for this synthetic exercise. Keep the token private. The native reporting application is at `/`.

To upload real documents, use the native reporting workspace. Inspect mode only indexes; replay mode needs prior claims, live extraction requires configured external provider and explicit permission. Never send unauthorised employer/customer documents to an external model. A citation match does not establish truth or regulatory applicability.

## Test

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q tests/test_useful_v22.py tests/test_native_v20.py tests/test_frontier_v10.py tests/test_shadow_v12.py
.\.venv\Scripts\python.exe -m pytest -q tests/test_python_v05.py tests/test_kernel_v06.py tests/test_guided_v07.py tests/test_expertise_v08.py tests/test_learning_final.py
```

Separate runs in the build environment: 111 + 57 + 100 + 38 = 306 passing tests, of which 35 are new. Browser integration uses actual Uvicorn HTTP responses forwarded through a Chromium bridge (direct navigation not tested in this release). `docs/v22-real-experiment.json` records the historical replay. Use `python scripts/reproduce_useful_v22.py PDF XLSX prior_proposals.json` with your authorised private originals. The archive excludes all real files, private notes, credentials and the database. The reproduction script prints aggregate counts only.

## Render original figures and materials

`python -m pip install -r requirements-publication.txt` then `python docs/visuals_v22/build_figures.py` and `python docs/build_useful_v22.py`. The source includes the SVG, PNG and React-compatible JSX. JSX is generated from the same SVGs; no live React application is embedded in the deck or PDF. PowerPoint uses fade transitions. See the paper for Harvard references and methodological limitations.

## Boundaries

Local single-user demonstration. No production IAM, tenant security, authenticated identity, autonomous scheduled dreaming, source-control replacement, Rust build, automatic policy promotion, live model comparison, or distributed infrastructure. No regulatory submissions. Withdrawals change membership rather than delete history; a separate retention/deletion mechanism is needed for sensitive records. SQLite records are not tamper-proof against an administrator. Notes with conflicting semantics need a human review; content hashing does not resolve meaning. The optional memory adapter never authorises tools or side effects. The oracle is pinned against accidental change; a code author can alter both the digest and cases, so real CI must protect both under separate review. No generalisation or performance claim beyond the measured local scope.

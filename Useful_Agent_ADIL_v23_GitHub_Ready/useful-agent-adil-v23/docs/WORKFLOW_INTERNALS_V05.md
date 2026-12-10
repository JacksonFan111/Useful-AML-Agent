# ADIL v0.5 — implementation internals

## Three responsibility boundaries

The React editor serializes a graph. The Python harness compiles it, owns state, and dispatches allowlisted tools. The model adapter, if enabled separately, proposes knowledge only. MCP is a transport, not a planner or an authorization system.

- `adil/harness.py::compile_graph`: Pydantic envelope validation, explicit node catalogue, unique IDs, one trigger, required named input ports, typed edges, topological sort, graph limits, bounded reflection configuration. O(V+E) traversal; the implementation uses a list queue, so worst-case queue shifts add overhead, bounded to 40 nodes.
- `adil/harness.py::run`: serial topological scheduling; state transitions succeeded/failed/skipped; branch routing via `true`/`false` handles; joins require both named inputs; each run stores graph digest, run ID, trace, tool outputs and durations in SQLite. A failed branch cannot be treated as successful merely because another branch completes. No arbitrary cycles or commands. Deadline is checked between calls; individual calls have their own timeout. No asynchronous scheduler or resumable checkpoints yet.
- `MCPConnection`: spawns `sys.executable -m adil.mcp_server`, opens stdio pipes, sends JSON-RPC initialize/initialized/tools/list/tools/call, correlates IDs, bounds response wait, terminates child on exit. Local 2025-11-25 subset, not full conformance. `ADIL_MCP=official` selects an optional official v1 SDK adapter using separate sessions and a FastMCP server; not exercised in this environment. No arbitrary remote endpoints.
- `dispatch`: same allowlist used by transports, checks domain scope, recomputes trusted batch in reason/evaluate, records candidate in DB, and gate checks stored candidate equality. There is no publish tool. A branch annotation is excluded from equality; it is routing metadata only.
- `Ingestion.plan`: trusted manifest defines what, where, when, how much, priority, authority and effective dates. Re-plan at ingest; admit synthetic sources under sandbox root only. File count and byte budgets. No arbitrary external ingestion or uploads.
- `documents.extract`: UTF-8 text/Markdown, pypdf, python-docx, openpyxl. Bounds PDF pages and ZIP expansion and extracted text. Spreadsheet cached values only. Native extraction offsets are extracted-text lines, not guaranteed original page coordinates. Optional Docling adapter not tested. No OCR, no hardened parser isolation.
- `Ingestion.reason`: controlled grammar `ALIAS A = B`, `REQUIRE A = B`, `The term A means B.`, `The A requires B.`; group by kind and subject, prefer minimum authority, preserve all citations, abstain on equal-rank conflict. Hash raw source bytes separately from extracted text. Exact line quotes support audit.
- `Ingestion.validate`: recompute complete expected claim set, compare equality, ensure unique document IDs and text hashes. MCP additionally re-reads manifest and bytes, preventing a self-hashed fabricated batch at that boundary.
- `Ingestion.refresh`: preserve admitted unchanged documents and ledger; evict removed, revoked, invalid, or changed-contract records; never release on incomplete corpus. Local single-process mode; a hostile process with DB access is outside its threat model.
- `Ingestion.evaluate`: baseline canonical mapping; propose aliases only from source-derived claims, never from evaluation labels. Evaluate development before/after, held-out strings and regression. Shadow cases recompute evidence matching, do not certify evidence. All gates must pass; candidate review only. The reflection node stops after one deterministic correction or abstention even if a larger iteration cap is configured; repeated identical extraction cannot improve it.
- `build_case`, `validate_case`, `review`: pinned pack digest, derived finding, evidence hash, recompute policy and finding, transactionally record human review. Human is a local demo user, not authenticated. A supplied verified flag is not proof of real authenticity. No regulated reporting or automatic decisions.

## Example graph and tool call

`template('aml')`: trigger -> plan -> ingest -> reason -> evaluate -> gate -> shadow; evaluate -> inspect; trigger -> preview -> validate. New `branch` has `true`/`false` output handles, new `merge` has `left`/`right` summary inputs. A graph with both is tested in `test_branch_merge_reflect`. 

```json
{"from":"branch","to":"n5","source_port":"true","target_port":"in"}
```

```json
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"plan_sources","arguments":{"domain":"aml","input":{"domain":"aml","as_of":"2026-12-10T00:00:00+00:00"},"config":{}}}}
```

## Evolution plan

The tested baseline uses SQLite, deterministic extraction, local MCP, and bundled React 16. The modern React 19/TypeScript/React Flow source is provided; TypeScript syntax was transpiled, but dependencies could not be fetched so no full type-check/build. The optional official MCP, Docling and OpenAI Agents SDK adapters are source-only until verified. `model_adapter.propose` is an explicitly enabled standalone experiment, not a canvas node. No Claude SDK integration, live model, DeepEval, Langfuse, Temporal, LangGraph, PostgreSQL/pgvector runtime or hardened worker sandbox is claimed. Dockerfile/Compose is provided and not executed here. Postgres migration schema is a design artifact. The next iteration should first prove modern dependency installation, then use an independent labelled corpus to evaluate live model extraction. The 66 ported probes establish selected behavioural parity, not exhaustive equivalence.

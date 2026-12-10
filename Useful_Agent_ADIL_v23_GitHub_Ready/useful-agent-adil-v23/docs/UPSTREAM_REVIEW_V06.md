# Reuse decisions — v0.6 (2026-12-10)

The Linux development principle of avoiding user-facing regressions is the engineering inspiration, not a claim of endorsement. ADIL keeps public graph/API behaviour stable and changes internal modules when tests justify it.

| Project / official source | Reuse decision | Verification |
|---|---|---|
| [Linux regression policy](https://www.kernel.org/doc/html/latest/admin-guide/reporting-regressions.html) | Freeze external behaviours and retain regression probes | Applied in development |
| [pluggy](https://pluggy.readthedocs.io/en/stable/) | Explicit trusted contract registration; no automatic loading | Installed and tested |
| [FastAPI](https://fastapi.tiangolo.com/) / [Pydantic](https://docs.pydantic.dev/) | API and typed contracts | Installed and tested |
| [pytest](https://docs.pytest.org/) | Regression and adversarial tests | Installed and tested |
| [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) | Use official client/server after integration test; current optional adapter pins v1; v2 needs migration | Not installed; local subset tested |
| [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/) / [Claude Agent SDK](https://platform.claude.com/docs/en/cli-sdks-libraries/overview) | Model reasoning behind a proposal-only boundary | OpenAI adapter inherited; no live model |
| [Docling](https://github.com/docling-project/docling) / [Docling Graph provenance](https://docling-project.github.io/docling-graph/fundamentals/graph-management/provenance/) | Rich parsing and source anchors; native fallback now | Docling not installed; native parsers tested |
| [React Flow](https://reactflow.dev/learn/customization/custom-nodes) | Replace custom editor after modern build and parity tests | Existing TSX source, build unverified |
| [n8n](https://docs.n8n.io/) | UX reference for nodes, connections and run history; no copied runtime, review licensing if embedding | Architecture research only |
| [Temporal](https://docs.temporal.io/develop/python/integrations) / [LangGraph](https://docs.langchain.com/oss/python/learn) | Durable scheduling/checkpoints when replay and workload justify it | Deferred |
| [Promptfoo](https://www.promptfoo.dev/docs/red-team/) / [Ragas](https://docs.ragas.io/en/latest/concepts/metrics/available_metrics/) | Red-team and evidence/retrieval evaluation when a live model is tested | Research only; pytest now |
| [OpenTelemetry](https://opentelemetry.io/docs/languages/python/instrumentation/) | Export spans with sensitive payload suppression | Deferred; local journal now |
| PostgreSQL / pgvector | Concurrent registry and retrieval when multi-user pilot warrants it | Target schema only; SQLite tested |

Package registry DNS remained unavailable (pypi.org resolution failed). We do not claim that researched dependencies were installed, cloned or executed. Pin compatible versions and review licenses/security before any institutional deployment.

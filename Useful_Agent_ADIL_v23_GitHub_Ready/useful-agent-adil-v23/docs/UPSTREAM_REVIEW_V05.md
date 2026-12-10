# Upstream design references

- DeepLearning.AI, Andrew Ng, [Agentic AI](https://www.deeplearning.ai/courses/agentic-ai): planning, tool use, reflection, multi-agent patterns and evaluation/error analysis. ADIL uses deterministic workflows first, not a claim of endorsement.
- [React Flow TypeScript](https://reactflow.dev/learn/advanced-use/typescript) and [handles](https://reactflow.dev/learn/customization/handles): custom node component, named typed handles. Modern source follows the documented APIs; installation unavailable.
- [Official MCP Python SDK stdio example](https://github.com/modelcontextprotocol/python-sdk/blob/main/examples/snippets/clients/stdio_client.py) and [migration guide](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/migration.md): v1 ClientSession and stdio transport, v2 API changes. Optional adapter targets v1 only.
- [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/agents/): structured output, model runtime separate from workflow executor. Optional standalone proposal adapter; no model calls here.
- [Docling](https://docling.ai/): structured conversion. Optional integration; tested baseline uses native Python parsers.
- [Y Combinator application guidance](https://www.ycombinator.com/howtoapply): concise product and concrete progress. No traction invented.

Public documentation inspected; external SDKs were not installed due to registry DNS. Existing ADIL v0.4 source was inspected and its frozen challenge suite executed. No claim of using upstream code beyond dependencies and documented API patterns.

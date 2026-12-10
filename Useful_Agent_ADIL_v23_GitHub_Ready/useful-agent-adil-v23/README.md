# Useful Agent / ADIL 2.3

**Give it a task. Show it the facts. Let it work. Check the result. Remember what helped.**

A small, runnable research prototype for everyday agents and evidence-backed enterprise applications. The default experience is a supermarket shopping planner; a separate financial reporting workspace preserves the prior ADIL runtime and memory research. It is not an unrestricted general-purpose autonomous agent.

![Useful Agent demo](docs/useful-demo-v23.png)

## Start in a minute

Python 3.11 or 3.12. On Windows, extract the ZIP, open the folder, and run `start.cmd` (or `./start.ps1` in PowerShell). On macOS/Linux:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn apps.useful_api:app --host 127.0.0.1 --port 4567
```

Open <http://127.0.0.1:4567>. Click **Load fictional example**, then **Find a shopping plan**. It totals NZ$11.50 using the supplied fictional price list. Choose Corner Market, confirm the NZ$2 maximum extra cost, and click Remember. Run again: NZ$13.00. Reduce the budget to NZ$12.00 and the cheaper option wins. Stop using the preference and run again: NZ$11.50. No API key, purchase, or live price feed is involved.

Use **Use your own prices** to import a CSV with `item,store,price_nzd` as its header. All prices must be comparable units. Unknown prices block a complete total. The planner does not know stock, delivery fees, food safety, or real-time prices. It stores source rows and checked results locally; review the list before shopping.

## Six questions

1. **Architecture:** a simple interface, a task interpreter, bounded tools, a checker and a memory store. Use ordinary code for known calculations; use a model for unclear language.
2. **Memory:** record experience; only an explicitly confirmed preference becomes active. Old revisions remain locally. A new task can ignore memory.
3. **Sources:** user-supplied CSV, authorised PDF/XLSX, and reviewed business records; web, databases and connectors require additional authorised integrations. A source label is not proof of current prices.
4. **Domain expertise:** learn from relevant examples, check outcomes, keep reviewed lessons, test on new cases. This is context/memory learning, not model-weight training. The supermarket task uses programmed rules; independent generalisation has not been shown.
5. **Reality:** generation, memory and coordination are separate engineering problems. See the [plain-English blog](docs/blog.md) and Anthropic's linked articles.
6. **Effective agent:** complete a useful bounded task, cite inputs, obey the budget, and stop if information is missing. Optional Claude drafts a task; it never buys anything.

## Workspaces

| Page | Purpose |
|---|---|
| `/` | Everyday shopping planner |
| `/reporting` | Previous native financial reporting application |
| `/memory` | Previous reporting memory and verification studio |
| `/docs` | v2.3 API documentation; earlier reporting endpoints remain available |

The existing reporting review token, if needed, is set in your shell (`ADIL_REVIEW_TOKEN`). Grocery preference confirmation is a local user action, not authentication. This is a loopback-only single-user prototype; do not expose it to the internet. The SQLite database defaults to `var/adil.sqlite3`. Withdrawing a preference excludes it from future tasks but does not erase the historical record. Use a disposable database for demos; do not put sensitive data into a public repository.

### Optional live model

The shopping app works offline. To let Claude turn plain English into a **draft** list, install `requirements-claude-live.txt`, set `ADIL_ENABLE_LIVE_MODEL=1`, `ADIL_CLAUDE_MODEL` to an API model you have access to, and `ANTHROPIC_API_KEY` in the environment. Restart, open the optional draft form and explicitly consent. Only the request and catalogue item names are sent; review the returned quantities and budget before running. Provider call is mocked/disabled in local validation, not tested with a live account. Do not send employer or customer information without permission.

## Verify

```bash
pip install -r requirements-dev.txt
python -m pytest -q tests/test_useful_v23.py tests/test_useful_v22.py tests/test_native_v20.py tests/test_frontier_v10.py tests/test_shadow_v12.py
```

This release also retains the older regression tests and CI job. See `docs/v23-test-results.txt`, `docs/v23-browser.txt`, and `docs/v23-real-experiment.json` for current-run evidence. `scripts/reproduce_useful_v22.py` accepts your own authorised PDF, XLSX and prior proposals and emits aggregate counts. Private historical files and knowledge are excluded. Original v2.2 reports are historical evidence, not new test runs. Browser integration used a test bridge to real HTTP API responses.

## GitHub-ready

The project is prepared for a new private or public Git repository. No remote has been created or pushed. Review the included historical synthetic fixtures and documentation before publishing; choose an appropriate licence and confirm you have rights to all material. Do not commit your database, keys, employer files or personal data.

```bash
git init
git add .
git commit -m "Useful Agent v2.3: simple, evidence-backed tasks"
git branch -M main
# Create your own empty GitHub repository, then set its actual remote:
git remote add origin YOUR_REPOSITORY_URL
git push -u origin main
```

## Boundaries

No production authentication, authenticated multi-tenant boundaries, autonomous online learning, general agent benchmark or regulatory submission. Historical reporting knowledge was replayed rather than freshly generated. Local source integrity and rule checks do not prove semantic truth. The shopping example is a bounded deterministic workflow, optionally augmented by Claude, not a claim of human-level expertise. Keep the design small until measured results justify more.

### Presentation source

`docs/presentation/build_v23.cjs` contains editable PowerPoint-generation code. To regenerate: `cd docs/presentation`, `npm install`, `npm run build`. The standalone blog is available at `docs/blog.html` or `docs/blog.md`.

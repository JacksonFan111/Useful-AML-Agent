# Useful AML Agent

**A research prototype for building useful, evidence-backed assistants.** This repository brings together an earlier synthetic AML investigation workflow and later experiments in financial reporting, verification, memory, and an everyday shopping planner.

The current default application is **Useful Agent 2.3**, a local shopping-planner demonstration. The AML workflow is an earlier, separate entry point—not the default app and not a production compliance product.

![Earlier v2.3 screenshot of the Useful Agent shopping demonstration](useful-demo-v23.png)

## Explore

- [Project showcase](https://jacksonfan111.github.io/Useful-AML-Agent/) — architecture, an interactive example, and project boundaries. GitHub Pages must be enabled as described below.
- [Application README](Useful_Agent_ADIL_v23_GitHub_Ready/useful-agent-adil-v23/README.md) — full v2.3 instructions, optional model setup, and limitations.
- [Project story](Useful_Agent_v23_Blog.md) — the ideas behind the work in plain English.
- [Earlier AML prototype](Useful_Agent_ADIL_v23_GitHub_Ready/useful-agent-adil-v23/docs/FINAL_RELEASE.md) — historical v0.9 workflow and its limitations.
- [Presentation](Useful_Agent_v23_Six_Questions.pptx) — six questions about useful agents.

## Run the current app locally

Requires Python 3.11 or 3.12. From the repository root in PowerShell:

```powershell
cd Useful_Agent_ADIL_v23_GitHub_Ready\useful-agent-adil-v23
.\start.cmd
```

Open <http://127.0.0.1:4567>, select **Load fictional example**, then **Find a shopping plan**. The example uses fictional prices and does not place an order. Save a Corner Market preference with a maximum NZ$2 premium to see how an explicit preference changes the result. A lower budget can override that preference.

On macOS or Linux:

```bash
cd Useful_Agent_ADIL_v23_GitHub_Ready/useful-agent-adil-v23
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn apps.useful_api:app --host 127.0.0.1 --port 4567
```

The app also serves the financial reporting workspace at `/reporting`, the reporting memory studio at `/memory`, and API documentation at `/docs`. The optional Claude integration requires separate setup and consent; the shopping example works without an API key.

### Explore the earlier AML workflow

From the same application directory, run the earlier server instead:

```powershell
.\.venv\Scripts\python.exe -m uvicorn apps.api.main:app --host 127.0.0.1 --port 4567
```

Open <http://127.0.0.1:4567>. Stop the current server first. This is a synthetic-only historical prototype; see its [release notes](Useful_Agent_ADIL_v23_GitHub_Ready/useful-agent-adil-v23/docs/FINAL_RELEASE.md) for what it can and cannot do.

## How it fits together

1. **Interface and task** — the user supplies a bounded task and source material.
2. **Sources and tools** — application code reads inputs and performs known calculations or workflow steps.
3. **Verification and review** — checks and source references support human review; they do not prove semantic truth.
4. **Memory** — explicitly confirmed preferences or reviewed notes can inform later work. Memory is not model retraining, and withdrawal does not delete history.

The v2.3 entry point is `apps/useful_api.py`; it mounts the reporting API. The earlier AML workflow uses `apps/api/main.py`. Both live in the application directory below.

## Repository guide

| Location | Contents |
| --- | --- |
| [`docs/`](docs/) | Static GitHub Pages showcase |
| [`Useful_Agent_ADIL_v23_GitHub_Ready/useful-agent-adil-v23/`](Useful_Agent_ADIL_v23_GitHub_Ready/useful-agent-adil-v23/) | Application, dependencies, tests, and versioned research |
| [`adil/`](Useful_Agent_ADIL_v23_GitHub_Ready/useful-agent-adil-v23/adil/) | Runtime, domain logic, verification, and memory modules |
| [`apps/`](Useful_Agent_ADIL_v23_GitHub_Ready/useful-agent-adil-v23/apps/) | API entry points |
| [`frontend/`](Useful_Agent_ADIL_v23_GitHub_Ready/useful-agent-adil-v23/frontend/) | Local application interfaces |
| [`tests/`](Useful_Agent_ADIL_v23_GitHub_Ready/useful-agent-adil-v23/tests/) | Regression and browser tests |
| [`docs/` in the application](Useful_Agent_ADIL_v23_GitHub_Ready/useful-agent-adil-v23/docs/) | Historical release notes, research, screenshots, and recorded results |
| [ZIP archive](Useful_Agent_ADIL_v23_GitHub_Ready.zip) | Original packaged snapshot; the extracted application is the working source |

The original bundle remains in place so existing paths and historical material continue to work. Use the extracted application as the source of truth; the ZIP is not automatically updated.

## Verify

From the application directory:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q tests/test_useful_v23.py tests/test_useful_v22.py tests/test_native_v20.py tests/test_frontier_v10.py tests/test_shadow_v12.py
```

The [application README](Useful_Agent_ADIL_v23_GitHub_Ready/useful-agent-adil-v23/README.md) describes the historical evidence and further tests. Software tests are not evidence of regulatory accuracy or independent generalisation.

To check the static showcase's budget and preference examples, run `node --test tests/showcase.test.cjs` from the repository root (Node.js 20 or newer).

## Publish the showcase

The repository includes a GitHub Actions workflow that deploys only the static `docs/` showcase on pushes to `main`. In **Settings → Pages**, set **Build and deployment → Source** to **GitHub Actions**, then run the workflow or push to `main`. The expected URL is <https://jacksonfan111.github.io/Useful-AML-Agent/>. The site is a static explanation and browser-only illustration; GitHub Pages does not run the Python application.

To preview it locally from the repository root:

```powershell
python -m http.server 8000 --directory docs
```

Open <http://127.0.0.1:8000>.

## Safety and status

This is a local, single-user research prototype, not an authenticated or production-ready service. Do not expose it to the internet or use it for real compliance decisions. Use fictional or authorised data only; never commit credentials, private documents, or local databases. Review publication rights and choose a licence before redistributing. No licence is currently specified.

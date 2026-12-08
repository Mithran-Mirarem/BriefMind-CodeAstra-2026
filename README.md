# BriefMind — Round 2 Build

**Evidence-First Project Brief & Scope Discovery**

BriefMind converts a pasted client project request into an editable project brief. It preserves the original request, labels findings as **Confirmed**, **Unclear** or **Missing**, flags vague language, suggests prioritised clarification questions, maps proposed dependencies between unresolved decisions, and generates a confirmed-only draft brief and deliverables checklist.

## What is implemented

- Single-request intake with original source text retained.
- Extraction of deliverables, explicit requirements, features, platforms, dates, budget references, target-audience mentions and responsibilities.
- Confirmed / Unclear / Missing requirement cards with source phrases for confirmed and unclear items.
- Vague phrase detection (for example: modern, simple, quickly, ASAP, secure and scalable), linked to structured clarification decisions where appropriate.
- Missing-decision catalogue with High / Medium / Low priority.
- Requirement completeness map (coverage indicator, not an approval score).
- Proposed dependency map between unresolved decisions.
- Clarification workflow: save a draft answer or explicitly mark an answer as received from the client; confirmed decisions can be reopened if the client changes an answer.
- Adaptive question list: client-confirmed answers close the linked clarification; draft answers remain open.
- Editable project brief, read-only status checklist, copy actions and Markdown export. Export first saves current brief edits so downloaded content is not stale.
- SQLite persistence for recent analysis sessions, scoped to a random browser workspace token so one browser's saved requests are not listed to another browser.
- Optional Gemini enhancement. The product works without an API key using its local evidence-first engine.

## Technology

- Python 3.11+
- FastAPI + Pydantic
- SQLite
- HTML, CSS and JavaScript frontend (no frontend build step or external JS framework required)
- Optional Gemini API via REST

The Round 1 plan proposed React/TypeScript. For the Round 2 solo MVP, the client was implemented as a lightweight dependency-free web interface served by FastAPI. This avoids a separate frontend build/deployment and keeps the core judge workflow in one deployable service. The backend remains Python/FastAPI as planned.

## Run locally

### Windows PowerShell

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn backend.app.main:app --reload
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn backend.app.main:app --reload
```

Open **http://127.0.0.1:8000**. API health is at `/api/health`; interactive API documentation is at `/docs`.

## Optional Gemini enhancement

The application works without a key. To enable a Gemini-assisted structured analysis pass:

1. Copy `.env.example` to `.env`.
2. Add your `GEMINI_API_KEY`.
3. Optionally set `GEMINI_MODEL` (default: `gemini-3.1-flash-lite`).
4. Restart the server. `python-dotenv` loads the `.env` file automatically.

The Gemini adapter is optional and server-side only. Its non-missing suggestions are merged only when the model returns a source phrase that appears in the original request. The application retains local analysis if the provider is unavailable or returns invalid data. The selected model and actual provider usage must be disclosed in the event submission if enabled.

## Data and privacy notes

- Project sessions are stored in SQLite (`backend/briefmind.db` by default). Set `BRIEFMIND_DB_PATH` to a mounted persistent path (for example `/var/data/briefmind.db`) when deploying with persistent storage. API access to a session requires the random workspace token stored in that browser's local storage; the database stores a hash of the token.
- This workspace token is an isolation measure for the demo, not full user authentication. Do not use it for confidential or production client documents.
- Do not paste secrets, passwords or unnecessary personal information into requests.
- Keep API keys server-side. Never commit `.env` or credentials.
- Draft answers are not automatically client-confirmed. The user must explicitly check the confirmation control.
- The dependency map is presented as a proposed relationship, not a fact about the project.
- For public deployment, configure persistent storage if sessions must survive instance replacement. The free Render filesystem may be ephemeral; use a persistent disk or hosted database for durable storage.

## Deployment (Render)

A `render.yaml` Blueprint is included. Push this folder to a GitHub repository, create a Render Blueprint from that repository, and deploy the `briefmind` service. After deployment, test `/api/health`, paste at least two sample requests, answer a clarification, edit the brief and test the export link. To enable the optional LLM pass, add `GEMINI_API_KEY` under the service's Environment settings; never put the key in source code. Set persistent storage or an external database if durable history is required. See the [Render Blueprint documentation](https://render.com/docs/blueprint-spec) for the current service configuration format.

The developer account owner must connect GitHub and authorise hosting. No account credentials are included in this project.

## Round 2 judge walkthrough

1. Open the deployed homepage.
2. Paste: `Build a modern website for my fitness studio quickly. It should help customers learn about classes and contact us.`
3. Select **Analyse request**.
4. Confirm the result shows `Website` as explicit, `modern` and `quickly` as unclear, and missing details such as pages, features, content ownership, deadline and acceptance criteria.
5. Open **Clarification**. Save one answer as a draft and see that it remains pending. Save another with the client-confirmed checkbox and confirm that the linked open decision closes.
6. Open **Project brief**. Verify that unresolved details remain `To be confirmed`, edit the overview/title, save, copy or export the Markdown brief.
7. Return to Overview and inspect the source phrases and dependency map.

## API endpoints

- `GET /api/health` (public health check)
- `POST /api/analyze` (requires `X-Workspace-Token`)
- `GET /api/sessions` (requires `X-Workspace-Token`)
- `GET /api/sessions/{id}` (requires `X-Workspace-Token`)
- `POST /api/sessions/{id}/answers` (requires `X-Workspace-Token`)
- `PUT /api/sessions/{id}/brief` (requires `X-Workspace-Token`)
- `DELETE /api/sessions/{id}` (requires `X-Workspace-Token`)
- `GET /api/sessions/{id}/export` (requires `X-Workspace-Token`)

## Testing

```bash
pip install pytest
python -m pytest -q
node --check frontend/app.js
python -m compileall -q backend
```

Expected automated result at the time of this package: **20 passed**.

## Contribution / AI disclosure

This is a solo project. The participant is responsible for the product design, frontend, backend, analysis rules, validation, testing, deployment and documentation. ChatGPT assisted with planning and generating portions of the source implementation. All libraries and any configured Gemini API/model usage should be disclosed accurately in the CodeAstra Round 2 submission. The product code in this repository is created for the CodeAstra build window; verify repository commits and timestamps reflect the actual work.

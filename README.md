# BriefMind — CodeAstra India 2026 Round 3 Release Candidate 1.4.0

**Evidence-First Project Brief & Scope Discovery**

BriefMind turns one pasted client project request into an editable, evidence-backed project brief. It preserves the original request, separates **Confirmed**, **Unclear** and **Missing** information, detects vague wording, exposes missing decisions and helps the user clarify scope without silently turning assumptions into requirements.

> **Round 2 baseline disclosure:** This is the CodeAstra Round 3 continuation of the BriefMind project submitted in CodeAstra Rounds 1 and 2. The Round 2 source is the starting baseline. Round 3 changes are documented in [`docs/ROUND3_CHANGELOG.md`](docs/ROUND3_CHANGELOG.md). Earlier code is not represented as newly written Round 3 work.

## Fit with the assigned CodeAstra BriefReady challenge

The Round 1 proposal identifies the organiser's **BriefReady** challenge: convert a pasted project request into a clear, editable brief without presenting assumptions as facts. BriefMind stays within that outcome:

- The user pastes one project request; the original wording is preserved.
- Explicit requirements are separated from ambiguous wording and missing decisions.
- Confirmed and unclear extractions are tied to phrases from the request; absence-based decisions are labelled as missing, not quoted as facts.
- The user clarifies gaps, keeps draft answers separate from client-confirmed answers and edits the resulting brief.
- The output remains a reviewable project brief and client questions. It is not an unrelated project-management suite or automated client-messaging product.

## The exact three Round 3 commitments

### 1. Dependency-aware clarification

- Decision prerequisites can be inspected and edited.
- Each open decision shows whether it is ready or waiting for prerequisites.
- A decision becomes ready only when every prerequisite is explicitly client-confirmed; a draft answer does not unlock downstream questions.
- The graph rejects self-links, unknown decision IDs and dependency cycles.
- Custom dependency changes are saved with before/after history.

### 2. Adaptive clarification

- The question queue is recalculated after answer, confirmation and reopening actions.
- Ready questions are ordered ahead of blocked questions, using prerequisite depth and priority.
- Draft answers remain pending and do not close a gap or unlock dependent questions.
- Client-confirmed answers close the corresponding gap and may unlock downstream decisions.
- Reopening a confirmed answer returns the decision to an open state and blocks dependent questions again.
- Repeated identical answer submissions are idempotent; write operations are serialized within the single application process.

### 3. Scope Change Lens

- Answer revisions record previous and updated values, status, confirmation state and timestamp.
- Scope snapshots include affected requirement cards, deliverables, unresolved items, brief sections, clarification readiness and downstream decisions.
- The interface shows before/after values and the resulting scope impact.
- Dependency-model edits have their own before/after history.
- Markdown export includes current dependencies and both answer and dependency histories.

## Complete workflow

1. Paste a project request (12–12,000 characters) and analyse it.
2. Review preserved source wording and evidence-linked requirement classifications.
3. Inspect and edit prerequisite links where useful.
4. Save an answer as a draft until the client has actually confirmed it.
5. Review the updated question queue, readiness states and Scope Change Lens.
6. Edit the project brief, save and export Markdown.
7. Reopen a confirmed decision when the client changes it; dependent questions update again.

## Round 2 features carried forward

- Single request intake and original wording preservation.
- Requirement DNA: Confirmed / Unclear / Missing with source evidence and reasons.
- Vague-term detection and linked clarification decisions.
- Missing-decision catalogue with High / Medium / Low priorities.
- Completeness map across project scope areas.
- Clarification queue with draft/client-confirmed distinction.
- Editable project brief and deliverables checklist.
- Copyable brief and client questions; Markdown export.
- Recent SQLite analyses scoped by a random browser workspace token.

## Additional reliability and scope fixes

- Usability/accessibility, security/data-protection and reliability/scale are structured answerable decisions. Vague words such as “simple”, “secure”, “robust” and “scalable” do not become orphan questions.
- Explicit measurable criteria close the corresponding gap rather than creating a duplicate decision.
- Brief edits are preserved when answers recalculate generated content.
- Invalid dependency graphs and invalid user input return controlled errors.
- Each API test uses a separate temporary SQLite database.

## Technology and architecture

- **Frontend:** HTML5, CSS3 and vanilla JavaScript.
- **Backend:** Python 3.11+, FastAPI and Uvicorn.
- **Validation:** Pydantic.
- **Persistence:** SQLite.
- **Analysis:** deterministic, evidence-first Python rules engine.
- **Optional AI adapter:** Gemini REST API, only when a server-side key is configured and the user opts in. Suggestions are advisory-only and never enter Confirmed Requirement DNA.
- **Testing:** pytest, FastAPI TestClient, Node JavaScript syntax check and Python compile check.
- **Hosting configuration:** Render Blueprint (`render.yaml`).

The frontend and API are served by one FastAPI service. No hosted AI model is required for the core workflow. No custom-trained machine-learning model is included or claimed.

## Run locally

### Windows PowerShell

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python -m pytest -q
node --check frontend/app.js
python -m compileall -q backend
uvicorn backend.app.main:app --reload
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q
node --check frontend/app.js
python -m compileall -q backend
uvicorn backend.app.main:app --reload
```

Open `http://127.0.0.1:8000`. Health check: `/api/health`. Interactive API docs: `/docs`.

The Round 3 release candidate identifies itself as version `1.4.0` with `release_stage: codeastra-round3` from `/api/health`. Verify these exact values on the public deployment before submitting; an older deployment must not be represented as the Round 3 build.

## API surface

All session-specific routes require `X-Workspace-Token`. The browser generates and stores a random token in local storage. The database stores its SHA-256 hash. This is workspace isolation for the MVP, not full user authentication.

| Method | Route | Purpose |
|---|---|---|
| GET | `/api/health` | Service status, version, release stage and optional-AI status. |
| POST | `/api/analyze` | Create an analysis session from pasted request text. |
| GET | `/api/sessions` | List sessions in the current browser workspace. |
| GET | `/api/sessions/{id}` | Retrieve one owned session. |
| POST | `/api/sessions/{id}/answers` | Save draft/client-confirmed answer and recalculate workflow. |
| PUT | `/api/sessions/{id}/dependencies` | Replace and validate prerequisite links. |
| PUT | `/api/sessions/{id}/brief` | Save user-edited brief fields. |
| GET | `/api/sessions/{id}/export` | Download Markdown with decision and scope histories. |
| DELETE | `/api/sessions/{id}` | Delete a session owned by the current workspace. |

## Testing

Latest local verification for this release candidate:

- `python -m pytest -q`: **49 passed**.
- `node --check frontend/app.js`: passed.
- `python -m compileall -q backend`: passed.

The tests cover the Round 2 baseline plus dependency editing, cycle rejection, prerequisite readiness, draft-vs-confirmed semantics, dependent-question recalculation, reopening, scope snapshots, transitive downstream impact, full Markdown history export, duplicate/concurrent submissions, user-edited brief preservation, all three Round 2 sample prompts and the Round 3 release identifier. See [`docs/ROUND3_TESTING.md`](docs/ROUND3_TESTING.md).

## Optional Gemini setup

The core system works without a key. To enable optional analysis assistance:

1. Copy `.env.example` to `.env`.
2. Add `GEMINI_API_KEY`.
3. Optionally set `GEMINI_MODEL`.
4. Restart the server.

The key is server-side only. Provider output is advisory. The local test run used the deterministic engine with no Gemini key configured. Actual provider configuration and use must be disclosed truthfully.

## Data, privacy and hosting limits

- SQLite sessions are stored at `backend/briefmind.db` by default. Set `BRIEFMIND_DB_PATH` to a mounted persistent path where the host offers one.
- The current Render Free configuration does not include a persistent disk. Data on the ephemeral filesystem is not guaranteed to survive service replacement or redeployment.
- Render Free services may sleep after inactivity, which can delay the first request after a quiet period.
- The workspace token is not account authentication or role-based access control. Do not use this MVP for confidential client documents.
- Do not paste passwords, API keys or unnecessary personal information into project requests.
- PDF/DOCX ingestion, external integrations, separate client logins and automated client messaging are not included.

## Deployment

**Do not use GitHub Pages to host the full application.** GitHub Pages serves static files only; it does not execute the FastAPI Python API or SQLite persistence. Use Render or another Python-capable application host for the single-service frontend + API. GitHub Pages may host static documentation only.

`render.yaml` configures one Python web service. Connect the public source repository to Render or create a Blueprint from it. After deployment, verify the homepage and `/api/health`; confirm `version` is `1.4.0` and `release_stage` is `codeastra-round3`. Then complete the signed-out judge journey in [`docs/ROUND3_TESTING.md`](docs/ROUND3_TESTING.md). Do not assume that an older deployment contains this source.

## Judge walkthrough

Follow [`docs/ROUND3_JUDGE_DEMO_SCRIPT.md`](docs/ROUND3_JUDGE_DEMO_SCRIPT.md). It demonstrates all three promised improvements within the original request-to-brief problem.

## CodeAstra submission checks

- Solo participation is allowed; the published team-size range is 1–4.
- Every participant submits their own Round 3 entry. For a solo entry, submit once personally and describe the role and work truthfully.
- Use the exact Round 1 registration details. The Round 1 team name is `miramithran30` (lowercase) and the registered email is `miramithran30@gmail.com`.
- CodeAstra's event page states that Round 3 shortlisted teams must reserve their seat and that the Round 3 participation fee is ₹399 per team. Confirm seat reservation and any applicable payment status.
- Round 3 submissions close **14 December 2026 at 11:59 PM IST**. All required links and documents must be submitted before the deadline.
- A shortlisting notice alone is not proof that a seat is reserved. Keep the event's confirmation and payment receipt.

## Contributions and AI disclosure

This is a solo project. The participant is VP Mithramoorthy. The CodeAstra Round 2 repository is the disclosed prior-stage baseline; Round 3 changes are separately recorded. ChatGPT was used as a significant development assistant for planning, code generation/refinement, test creation, debugging support and documentation. The participant is responsible for reviewing, running, testing, understanding and explaining the submitted application. See [`AI_AND_COMPONENT_DISCLOSURE.md`](AI_AND_COMPONENT_DISCLOSURE.md).

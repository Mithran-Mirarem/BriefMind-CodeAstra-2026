# BriefMind — Round 2 Implementation Report

## 1. Round 2 deliverable

BriefMind is a browser-based project scope discovery tool. A user pastes one project request and receives a structured review with Confirmed, Unclear and Missing classifications, source phrases, vague-language flags, prioritised clarification questions, a decision dependency map, a draft brief and a deliverables checklist.

## 2. Implemented workflow

1. **Request intake:** accepts one text request (12–12,000 characters) and retains the exact original text.
2. **Requirement extraction:** detects named deliverables, common features, explicit action statements, dates, budget references, platforms and stated responsibilities.
3. **Three-way classification:** identifies explicit details as Confirmed, vague phrases as Unclear, and absent decision categories as Missing.
4. **Evidence traceability:** stores exact source phrases for Confirmed and Unclear items. The local engine checks that source phrases are present in the original request; feature and vague-term evidence uses precise matches rather than arbitrary fixed-width snippets.
5. **Vague-term detection:** includes terms such as modern, simple, user-friendly, quickly, ASAP, robust, secure, scalable, attractive, seamless and professional.
6. **Missing-decision prioritisation:** suggests questions for pages/screens, functionality, audience, content, deadline, acceptance, platform, integrations, responsibilities, design and budget. Explicit audience mentions (for example, college students or customers) are extracted as Confirmed users instead of simultaneously appearing as missing.
7. **Dependency mapping:** displays proposed relationships between open decisions. These are explicitly described as suggestions, not project facts.
8. **Adaptive clarification:** allows draft answers and client-confirmed answers to be recorded separately. A draft answer does not close the open question. A confirmed answer can be reopened if the client later changes it; the earlier confirmation is removed until reconfirmed.
9. **Scope Change Lens:** stores the previous answer, new answer, confirmation state and potentially affected scope areas.
10. **Brief generation and editing:** generates an editable brief, confirmed requirements, constraints, responsibilities, acceptance criteria, open items and a checklist. Unresolved information remains To be confirmed.
11. **Export and persistence:** saves analysis sessions in SQLite and exports a Markdown brief. The export action saves the current editor fields first, and the initial project title is present even before the user saves the editor.

## 3. Technical architecture

- Frontend: HTML, CSS and JavaScript (served by FastAPI; no Node build is required for this Round 2 solo MVP).
- Backend: Python + FastAPI.
- Validation: Pydantic and deterministic evidence/source checks.
- Storage: SQLite; database location can be configured with `BRIEFMIND_DB_PATH` for a persistent mounted volume.
- Optional LLM: Gemini REST API adapter (`GEMINI_API_KEY`, `GEMINI_MODEL`). The app does not require an API key to perform its core workflow.
- Deployment: one FastAPI service serves both UI and API. A Render Blueprint and Dockerfile are included.

### Implementation change from Round 1

The Round 1 plan proposed React + TypeScript. For the solo Round 2 build, the frontend was implemented as a dependency-free HTML/CSS/JavaScript client served from the same FastAPI service. This reduces deployment complexity and removes the frontend build dependency while retaining the planned Python API, evidence validation and workflow capabilities. The implementation change should be disclosed in the Round 2 submission.

## 4. Tests performed

Local test suite after the regression fixes: `python -m pytest -q` — **20 tests passed**.

The tests cover:

- Workspace-scoped list/read/update/export/delete access; a second browser token cannot read another workspace's session.
- Vague-term and missing-information detection.
- Avoiding assumptions about e-commerce features that were not stated.
- Explicit feature/deadline extraction and source phrase validity.
- Draft answers remaining pending until client confirmation.
- Client-confirmed answers closing the corresponding clarification and recording a change event.
- Reopening a confirmed answer, removing its confirmation item, restoring the unresolved gap and updating exports.
- Exact evidence snippets without mid-word clipping; duplicate requirement and clarification suppression.
- Correct audience and booking extraction for the CodeAstra sample college-facility request.
- Brief overview quality, checklist deduplication and initial export title handling.
- API health, analysis creation, session retrieval, static frontend delivery, Markdown export, brief updates and persistence of unresolved fields.

Additional smoke test examples:

- “Build a modern website for my fitness studio quickly. It should help customers learn about classes and contact us.”
- “Develop an online store for handmade products with product listings, shopping cart, online payments, order tracking and an admin dashboard. The client will provide product images. Deliver within 8 weeks.”
- “Create a mobile app for college students to book campus facilities. It should be simple and secure, and launch in 6 weeks.”

Across these examples, the local engine produced source-validated explicit items; it did not infer a cart, payment gateway or admin dashboard from the mere phrase “e-commerce website.”

## 5. Known limitations

- The local analysis engine is a practical rules-based baseline, not a trained domain-specific model. It can miss unusual phrasing, infer too little from uncommon wording, or require human review for context-specific meaning.
- Gemini enhancement is optional and was not used during local tests because no API key was configured in the build environment. If enabled later, disclose the provider and model actually used.
- The dependency map is based on a small rule set and proposes relationships; it does not infer a complete project plan.
- The brief is a draft, not a contract or an automatically client-approved specification.
- The app currently has no login or multi-user access control. Use synthetic or non-confidential examples in a public demo.
- SQLite storage on a free cloud instance may be ephemeral unless persistent storage is configured.
- The system does not estimate project cost or guarantee whether a requested deadline is feasible.

## 6. Responsible use

- A missing item has no source quote because the request contains no evidence for it.
- A Confirmed or Unclear item includes the source phrase that triggered it.
- A user-written draft answer is distinct from an answer explicitly marked as received from the client.
- Session APIs require a random browser workspace token; the database stores its SHA-256 hash to isolate normal browser workspaces. This is not full user authentication.
- Do not paste passwords, secrets or unnecessary personal data. Use synthetic examples in a public demo.
- Keep AI API keys server-side and out of GitHub.

## 7. Individual contribution

Solo participant: VP Mithramoorthy. Planned responsibilities include problem interpretation, requirements/workflow design, frontend, FastAPI backend, analysis logic, optional LLM adapter, evidence validation, persistence, tests, packaging, deployment configuration and documentation. ChatGPT assisted with planning and source-code generation; that assistance must be disclosed accurately.

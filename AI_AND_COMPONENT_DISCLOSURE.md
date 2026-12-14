# CodeAstra Round 3 — AI, prior-code and component disclosure

## CodeAstra prior-stage source baseline

- BriefMind is the project submitted in CodeAstra Round 1 and continued in CodeAstra Round 2 and Round 3.
- The CodeAstra Round 2 BriefMind source is the starting codebase for Round 3. The project is not represented as a brand-new application written from zero in Round 3.
- Existing frontend structure, FastAPI service, deterministic analysis engine, SQLite persistence, Render configuration, optional Gemini adapter and Round 2 tests form the disclosed prior-stage baseline.
- Round 3 changes are identified in `docs/ROUND3_CHANGELOG.md`; the new release identifier is `1.4.0` / `codeastra-round3`.
- Only changes actually made during the official CodeAstra Round 3 window are claimed as Round 3 improvements. No earlier work is backdated or represented as new work.

## Significant AI development assistance

- ChatGPT was used as a significant development assistant for planning, code generation/refinement, test creation, debugging support and documentation during the Round 3 work.
- The solo participant remains responsible for reviewing, running, testing, understanding and explaining the final application.
- No AI-generated work is claimed to be independently authored without assistance.

## Runtime AI / model integration

- The default analysis path is a deterministic, evidence-first Python rules engine. The core workflow does not require an external model.
- An optional Gemini REST adapter exists in the source. It only runs when a valid server-side `GEMINI_API_KEY` is configured and the user explicitly opts in for that request.
- Gemini suggestions remain in a separate advisory panel. They are not merged into Requirement DNA and cannot become Confirmed requirements automatically.
- If no key is configured or the provider fails, the app uses local analysis. Provider requests have a finite timeout.
- No custom-trained machine-learning model is included or claimed.
- The local Round 3 automated test run used the deterministic path without a Gemini key. The live deployment's `/api/health` must be checked before reporting runtime AI configuration or actual provider use.

## Libraries and external services

- FastAPI, Uvicorn, Pydantic, HTTPX, python-dotenv, SQLite and browser-native HTML/CSS/JavaScript.
- Render is the configured hosting provider.
- The source package contains project code and standard dependencies; no credentials, local SQLite database or environment secrets are included.
- Third-party library licences must be respected. Dependencies are declared in `requirements.txt`.

## Human review and data handling

- Source-backed extraction is distinguishable from generated missing-decision prompts.
- A saved draft answer is not a client-confirmed answer.
- A decision is marked client-confirmed only when the user explicitly confirms that the answer came from the client.
- Dependency links are proposed workflow relationships, not client requirements.
- The browser workspace token is an isolation mechanism, not complete user authentication.
- Users should not enter passwords, API keys or unnecessary personal data.

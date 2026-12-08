# AI and Component Disclosure — BriefMind Round 2

- **AI assistance used in development:** ChatGPT assisted with project planning, architecture and generation/refinement of portions of the source code, tests and documentation.
- **External LLM runtime:** Optional Gemini REST integration is included. It is inactive unless `GEMINI_API_KEY` is configured on the server. No Gemini API key was configured during the local test run; those tests used the deterministic local analysis engine.
- **Model default:** `gemini-3.1-flash-lite` (overridable using `GEMINI_MODEL`). The model actually used, if enabled for the public demo, should be reported in the submission.
- **Frameworks/libraries:** FastAPI, Pydantic, Uvicorn, HTTPX, python-dotenv, SQLite and browser-native HTML/CSS/JavaScript. External service: Gemini API only if configured.
- **Templates / reused code:** No pre-existing project application template or prior project code was intentionally incorporated. Standard open-source packages and frameworks are used according to their licences.
- **Human oversight:** The product presents analysis as a draft, keeps draft answers separate from client-confirmed answers, and does not automatically publish, send or approve anything.

Update this disclosure if any additional service, AI coding tool, model, library or reused component is added before final submission.

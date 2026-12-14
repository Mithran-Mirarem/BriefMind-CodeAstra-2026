# BriefMind — Round 3 testing record

## Automated checks executed in the Round 3 working tree

Commands:

```bash
python -m pytest -q
node --check frontend/app.js
python -m compileall -q backend
```

Latest recorded result:

- `python -m pytest -q`: **49 passed**.
- `node --check frontend/app.js`: exited successfully with no syntax errors.
- `python -m compileall -q backend`: exited successfully with no compilation errors.

The 49 tests include the 20 Round 2 baseline checks and 28 Round 3 / release-hardening tests added for dependency editing, dependency-cycle validation, prerequisite readiness, answer reopening, scope-diff snapshots, transitive downstream impact, full before/after scope-history export, idempotency, concurrent duplicate submissions and dependency-history export, vague-term links to answerable usability/security/reliability decisions, and explicit criteria that close those gaps.

## Round 2 sample scenario regression

The fitness-studio website, college-facility mobile app and handmade e-commerce examples are exercised through the analysis and Markdown-export API. Tests verify that original input is retained, each question references a current decision, every emitted source quote is an exact substring of the submitted request, and the export contains dependency and scope-history sections.

A full end-to-end API journey is also tested: prerequisite answer saved as draft, client confirmation, dependent question unlock, revised answer, reopened decision, downstream blocking and export of the complete history.

## Required judge journey

| Step | Action | Expected result |
|---|---|---|
| 1 | Open the deployed homepage without signing in. | BriefMind loads; it does not redirect to localhost, a repository or a login page. |
| 2 | Paste a normal project request and analyse it. | Original request is retained; evidence and missing decisions are shown. |
| 3 | Open the dependency map. | Prerequisite arrows and ready / waiting states are visible. |
| 4 | Edit prerequisite links and save. | Graph persists; question readiness and order recalculate. A cycle is rejected with a readable message. |
| 5 | Save a prerequisite answer as a draft. | The answer remains pending; downstream questions stay blocked. |
| 6 | Confirm the same answer as client-confirmed. | The question closes; downstream questions become ready; Scope Change Lens shows before/after effects. |
| 7 | Reopen the confirmed decision. | The parent gap returns; dependent questions become blocked again; history is retained. |
| 8 | Save the brief, refresh the page and reopen the session. | Saved decisions, graph, brief and history remain available within the same browser workspace, subject to host storage persistence. |
| 9 | Export Markdown. | Export contains original request, confirmed requirements, open decisions, dependencies, readiness and both histories. |
| 10 | Repeat the same answer submission. | No duplicate revision is created. |

## Negative and edge cases covered by automated tests

- Request text below the minimum length.
- Whitespace-only clarification answers.
- Missing workspace token and cross-workspace session access.
- Unknown decision and dependency IDs.
- Dependency self-links and graph cycles.
- Vague terms such as simple, secure, robust and scalable are mapped to valid, saveable decisions.
- Explicit accessibility, security-control and reliability targets close their corresponding decision gaps.
- Duplicate dependency links.
- Draft answer does not unblock dependents.
- Reopening a previously confirmed parent re-blocks dependent questions.
- Repeated identical answer saves do not create duplicate change-log records.
- Concurrent duplicate answer requests are serialized in the single server process.
- Dependency and scope histories persist and appear in Markdown export.
- Optional Gemini enhancement requires an explicit opt-in and suggestions remain separate from confirmed requirement records.
- User-edited title, overview, constraints, responsibilities and acceptance criteria survive subsequent answer recalculation and appear in scope snapshots/export.
- Re-saving an equivalent dependency graph is idempotent even if provenance metadata changes.
- Integrations completeness coverage is present and closes only when integration is explicitly mentioned.
- API tests use isolated per-test SQLite databases to prevent state leakage between tests.

## Browser-interface verification boundary

A local headless Chromium attempt was made against the working FastAPI service but navigation was blocked by the execution environment (`ERR_BLOCKED_BY_ADMINISTRATOR`). No claim of automated browser-based visual testing is made. The participant supplied current UI screenshots on 14 December 2026 showing the analysis overview and dependency map. Those screenshots show an initial state; an empty Scope Change Lens is expected before a decision is changed. The synthetic Markdown export in `examples/round3_synthetic_scope_change_demo.md` and the automated API journey tests provide before/after history evidence. A signed-out browser test on the newly deployed Round 3 release remains mandatory.

## Deployment verification still required

The local automated tests do not prove that the latest source is running on the public host. The release health endpoint must identify version `1.4.0` and release stage `codeastra-round3`; any other values indicate a stale or different deployment. After pushing and deploying, test the public homepage and `/api/health`, then complete the judge journey above in a private/incognito browser. Confirm the deployed repository is public, the deployment points to the expected commit and the final PDF link is viewable without signing in.

Do not claim a live deployment test until those exact checks have been performed on the new deployment.

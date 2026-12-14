# BriefMind — Round 3 change log

**Round 3 event window:** 11 December 2026, 11:59 PM IST to 14 December 2026, 11:59 PM IST.

**Release candidate:** BriefMind version 1.4.0, release stage `codeastra-round3`.

**Baseline:** BriefMind CodeAstra Round 2 source. Earlier code is explicitly disclosed in `AI_AND_COMPONENT_DISCLOSURE.md` and is not claimed as newly written Round 3 work.

## Round 3 implementation changes (working tree)

### Promise 1 — Dependency-aware clarification

- Added an editable prerequisite model per decision.
- Added clear ready / blocked / client-confirmed states to decision nodes.
- Added parent-to-child relationship rows so a judge can inspect the exact direction of each prerequisite link.
- Added a multi-select-by-checkbox editor that works with touch and keyboard navigation.
- Added validation for unknown decision IDs, self-links and cycles; duplicate links are normalised.
- Recalculates question readiness and order when the graph is changed.
- Persists custom graphs with the session and adds before/after dependency-model history.

### Promise 2 — Adaptive clarification

- Rebuilds clarification questions following answer updates and reopening.
- Draft answers do not resolve a gap or unblock downstream questions.
- Client-confirmed prerequisite decisions unblock dependent questions.
- Reopening a client-confirmed prerequisite makes dependent questions wait again.
- Question ordering uses readiness, dependency depth, priority and stable decision ID.
- The API returns an explicit `changed` flag, and repeat identical saves are idempotent.
- Write operations are serialized within the single application process to avoid duplicate state updates from simultaneous judge double-clicks.

### Promise 3 — Scope Change Lens

- Captures before/after decision answer, status and confirmation state.
- Captures requirement cards, deliverables, unresolved items, relevant brief sections, question readiness, newly ready / newly blocked questions and closed clarification prompts.
- Shows downstream decisions and an impact summary in the UI.
- Adds a separate dependency-model revision history with before/after links.
- Extends Markdown export to include dependency readiness, dependency edits and complete before/after snapshots for every answer revision.
- Includes downstream dependency impact through the transitive prerequisite graph, not only immediate child decisions.

## Additional scope-analysis completeness fix

- Added structured decision categories for usability/accessibility, security/data protection and reliability/scale. This ensures vague terms such as “simple”, “secure”, “robust” and “scalable” map to actual answerable decisions rather than unpersistable clarification prompts.
- When the request already contains measurable criteria for one of these areas, the vague-term review marks that topic as covered instead of creating a redundant gap.
- Added regression checks for both unresolved vague terms and explicitly covered criteria.

## Reliability and usability hardening

- Added test cases for custom graph editing, cycles, unknown edges, dependent-question readiness, re-opening, scope snapshots, transitive impact, complete history export, idempotent submissions, concurrent duplicate submissions, saved history, export, and valid usability/security/reliability clarification links.
- Replaced the dependency editor's keyboard-modifier-dependent multi-select with labelled checkboxes for clearer mobile and keyboard use.
- Prevented the Copy Brief action from proceeding when saving the brief fails.
- Kept the optional Gemini provider isolated behind a finite timeout and local-engine fallback.
- Made Gemini explicitly opt-in in the request UI and API; it is disabled by default even when a server key exists.
- Kept all Gemini output in a separate advisory panel; model suggestions never enter Requirement DNA or become Confirmed requirements.
- Fixed a JavaScript syntax defect in the advisory panel before release packaging.
- Made semantically unchanged dependency saves idempotent even when edge metadata changes from catalog to user.
- Preserved user-edited brief fields as add/remove patches over regenerated baseline data, so later answers do not erase edits; added a scope-diff regression for this interaction.
- Added Integrations to the completeness map and tested absent vs explicitly named integration coverage.
- Gave each API test an isolated temporary SQLite database to prevent cross-test session leakage.
- Added API journey tests for all three Round 2 sample prompts plus a complete draft → client-confirm → revise → reopen → export workflow.
- Added validation limits for brief list length, item length and decision ID length.

## Current state

Latest automated suite: 49 passed (20 Round 2 baseline checks, 28 Round 3 / hardening checks, and one release-identity health check). JavaScript syntax validation and Python compilation checks pass.

This changelog describes changes present in this working tree. Do not mark the new build as deployed or as a final live release until the updated source has been pushed to the public repository, Render has completed a fresh deployment, and the deployed URL has passed the signed-out end-to-end checks listed in `ROUND3_TESTING.md`.


### Release-identification safeguard

- Added API version `1.4.0` and release stage `codeastra-round3` to `/api/health`. This lets a judge distinguish the Round 3 deployment from a stale Round 2 deployment.
- Added an automated health test for the exact version and release-stage values.

# CodeAstra India 2026 — Round 3 pre-submission audit

**Prepared:** 14 December 2026 (IST)
**Project:** BriefMind — Evidence-First Project Brief & Scope Discovery
**Registered Round 1 team:** `miramithran30` (exact lowercase spelling)
**Participant:** VP Mithramoorthy — individual / solo entry
**Registered participant email:** `miramithran30@gmail.com`

This document checks the project against the CodeAstra BriefReady problem, Round 2 feature carry-forward, the exact three Round 3 commitments, published judging criteria and operational submission requirements. It distinguishes locally verified work from public release tasks.

## 1. Problem-statement and solution alignment

The Round 1 proposal identifies the organiser's **BriefReady** challenge: convert one pasted project request into a clear, editable brief without presenting assumptions as facts. The current project remains within this scope:

- Preserve the original client request.
- Show source-linked Confirmed and Unclear details; mark absent information as Missing.
- Detect vague language and link it to structured clarification decisions.
- Prioritise missing decisions through editable prerequisite relationships.
- Separate draft answers from client-confirmed answers.
- Produce an editable brief, deliverables checklist, unresolved items and Markdown export.

The project does not claim to be a CRM, automated client-messaging system, project-management suite, contract generator or price/effort estimator.

## 2. Round 2 capability carry-forward

| Required capability | Round 3 source status | Verification evidence |
|---|---|---|
| Request intake and original wording | Included | API workflow and three sample-scenario tests |
| Requirement DNA: Confirmed / Unclear / Missing | Included | Evidence and extraction tests |
| Vague-term detection | Included | Vague terms map to saveable decisions |
| Missing-decision catalogue and priorities | Included | Engine and API tests |
| Completeness map | Included, with Integrations coverage | Integration coverage tests |
| Dependency map | User-editable, cycle-checked | Dependency API tests |
| Adaptive clarification | Draft, confirm, reopen and order changes | API journey tests |
| Editable brief | Human edits survive later answer recalculation | Persistence and export tests |
| Deliverables checklist and unresolved items | Included | Workflow and export tests |
| Scope Change Lens | Before/after snapshots and downstream impact | Scope-history tests |
| Copy / Markdown export | Included | API export tests |
| Recent analyses / workspace isolation | Included | Session ownership tests |

## 3. The exact three Round 3 commitments

1. **Dependency-aware clarification:** inspectable/editable prerequisite links, readiness states, cycle validation and prerequisite-based ordering.
2. **Adaptive clarification:** recalculate unresolved questions after answers while preserving draft/client-confirmation provenance; reopening restores dependent blockers.
3. **Scope Change Lens:** before/after differences in affected requirements, deliverables, brief sections, open decisions and downstream questions.

These names and intentions remain the same as the CodeAstra Round 2 submission. See `docs/ROUND3_CHANGELOG.md` and `docs/ROUND3_JUDGE_DEMO_SCRIPT.md`.

## 4. Reliability and negative-case checks

The latest local suite contains 49 tests. It checks short and whitespace-only requests, excessive brief edits, unknown decision/dependency IDs, self-links, graph cycles, blank answers, duplicate and concurrent submissions, workspace isolation, draft versus client-confirmed state, reopening, export consistency, all three sample requests and the release-version health response. Each API test receives its own temporary SQLite database.

Latest local checks on 14 December 2026:

- `python -m pytest -q` — **49 passed**.
- `node --check frontend/app.js` — passed.
- `python -m compileall -q backend` — passed.
- FastAPI TestClient sample and complete workflow checks — passed.

These results are local source-package evidence. They do not prove that the latest code is deployed publicly.

## 5. Public release and hosting risks

- The full application requires Python FastAPI and SQLite. GitHub Pages serves static files only; it cannot run this backend. Use Render or another Python-capable host for the complete application.
- The Round 2 public URL is not proof of the Round 3 build. The Round 3 repository commit must be deployed and verified.
- The Round 3 health response must report `version: 1.4.0` and `release_stage: codeastra-round3`. If it reports another version, the expected release is not running.
- The current Render Free configuration has no persistent disk; SQLite data is not guaranteed to survive service replacement or redeployment. The service may sleep after inactivity.
- Use one canonical public repository and connect the Render service to that repository and branch.
- Verify the homepage, `/api/health`, analysis, dependency editing, draft/client-confirmed transitions, reopening, Scope Change Lens, brief save and Markdown export from a signed-out/private browser.

## 6. CodeAstra participation and submission checks

- The published CodeAstra page allows individual / solo participation and a team size of 1–4.
- Every participant makes their own Round 3 entry. A solo participant must submit their own form, describe their role and state their personal contribution.
- The registered Round 1 details are fixed after Round 1. Preserve the exact team name `miramithran30` and registered email `miramithran30@gmail.com` in event forms.
- The CodeAstra event page states that the Round 3 participation fee is ₹399 per shortlisted team and that a finalist seat must be reserved. Confirm the seat and applicable payment status; do not assume a shortlisting notice alone means the seat is reserved.
- Round 3 submissions close **14 December 2026 at 11:59 PM IST**. Every listed item must arrive before the deadline.
- The final product link must open without sign-in and must lead to a running product, not a repository or video.
- The source repository must be public, and the report/PDF link must be accessible to a signed-out judge.

## 7. AI, prior code and participant contribution

The CodeAstra Round 2 BriefMind source is the prior-stage baseline for this Round 3 continuation. Round 3 work is documented separately; no prior source is represented as new Round 3 work. ChatGPT was a significant development assistant for planning, implementation refinement, test creation, debugging support and documentation. The default runtime analysis is deterministic and evidence-first. Optional Gemini assistance is opt-in and advisory-only; the local tests did not use a Gemini API key. No custom-trained ML model is claimed.

This is an individual / solo build by VP Mithramoorthy. The participant is responsible for the product scope, implementation review, frontend/backend changes, evidence and decision logic, test design and execution, deployment preparation and documentation.

## 8. CodeAstra judging alignment

| Published criterion | Evidence in this release candidate | Remaining check |
|---|---|---|
| Product completeness — 25 | Request → evidence → decisions → clarification → editable brief → Markdown export; Round 2 capabilities carried forward. | Deploy and test full journey signed out. |
| Three promised improvements — 20 | Editable prerequisite graph; provenance-aware adaptive questions; before/after scope and dependency history. | Demonstrate all three in one fresh session and export. |
| Reliability — 20 | 49 tests, edge cases, idempotency, workspace separation, reopening and export. | Repeat main journey on deployed service. |
| Usability / real-world fit — 20 | Evidence visibility, readiness states, draft/client-confirmed distinction and editable brief. | First-time judge completes demo without walkthrough. |
| Documentation / roadmap — 15 | README, API reference, test record, judge script, changelog, disclosure and product roadmap. | Ensure public repository contains this exact source release and linked PDF. |

This mapping identifies evidence; it does not predict a score or guarantee a win.

## 9. Overall status

**Local source quality:** 49 tests passing; JS syntax and Python compilation pass.
**Problem alignment:** aligned with the assigned BriefReady request-to-brief workflow.
**Round 3 commitments:** implemented in local source and covered by regression tests.
**Public release:** pending until this exact source is pushed, deployed and verified signed out.
**CodeAstra seat/submission:** participant must confirm seat reservation, applicable payment and their own Round 3 form entry.

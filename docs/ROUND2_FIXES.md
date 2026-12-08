# BriefMind Round 2 — Regression Fixes

This revision addresses defects found during review of the fitness-studio, college-facility and handmade-store examples.

## Fixed

1. **Target-user extraction:** explicit phrases such as “for college students” and “help customers learn” now generate Confirmed Users items and mark Users as covered.
2. **Booking detection:** “book campus facilities” is recognised as an explicit booking/scheduling capability rather than leaving the entire feature category missing.
3. **Atomic evidence:** feature, vague-term, deliverable and platform evidence uses exact matched phrases; no fixed-width snippets that start or end mid-word.
4. **Duplicate requirement suppression:** composite sentences already represented by deliverable/feature cards are not repeated as redundant Explicit requirement cards. Responsibility and deadline sentences are represented by their dedicated categories instead of being repeated.
5. **Duplicate clarification suppression:** vague terms that are already covered by structured design or timeline gaps link to those decisions instead of generating a second client question.
6. **Vague-term navigation context:** the Overview panel shows whether a vague term should be resolved, has a draft answer, or has been client-confirmed in its linked decision.
7. **Project overview quality:** the brief now uses a readable summary of explicit deliverables, features, users, constraints and responsibilities instead of joining unrelated labels into an awkward sentence.
8. **Clarification reversal:** previously client-confirmed answers can be reopened in the Clarification tab. Confirmation removes the old Missing requirement card; reopening removes the old confirmation artifact and restores the Missing card so requirement cards, open counts and the brief/checklist stay consistent.
9. **Brief synchronization:** clarification updates synchronize affected constraints, responsibilities, acceptance criteria, confirmed requirements and unresolved fields.
10. **Checklist hygiene:** duplicate checklist entries are removed; status checkboxes are presented as read-only indicators rather than inert controls.
11. **Export correctness:** initial exports include a useful project title, and the Export button saves current editor changes before downloading.
12. **Database path:** added `BRIEFMIND_DB_PATH` configuration so a deployment with a mounted persistent volume can retain SQLite sessions across service replacement.
13. **Input validation:** reject whitespace-only answers and project titles before they can corrupt clarification or export state.
14. **Test coverage:** expanded automated tests from 7 to 20 regression tests.

## Reproducible sample cases

### Fitness studio

Input: `Build a modern website for my fitness studio quickly. It should help customers learn about classes and contact us.`

Expected: Website confirmed; customers recognised as the audience; class/service information and contact/enquiry capability confirmed; modern and quickly unclear; one design question and one timeline question rather than duplicates.

### College facility booking

Input: `Create a mobile app for college students to book campus facilities. It should be simple and secure, and launch in 6 weeks.`

Expected: Mobile application confirmed; college students confirmed as target users; booking/scheduling confirmed; six-week timing confirmed; simple and secure flagged Unclear; target users is not also reported as Missing.

### Handmade e-commerce store

Input: `Develop an online store for handmade products with product listings, shopping cart, online payments, order tracking and an admin dashboard. The client will provide product images. Deliver within 8 weeks.`

Expected: Only the named features confirmed; client image provision recognised as a responsibility; eight-week delivery recognised as a constraint; no duplicate full-sentence requirement card; no unsupported audience inferred.

## Verification commands

```bash
python -m pytest -q
node --check frontend/app.js
python -m compileall -q backend
```

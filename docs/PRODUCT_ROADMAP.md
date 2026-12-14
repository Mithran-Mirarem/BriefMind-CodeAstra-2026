# BriefMind — Product roadmap and future development

This roadmap distinguishes the current MVP from future work. Roadmap items are not implemented features unless verified in the current deployed version.

## Current product boundary

BriefMind currently supports pasted-text request intake, evidence-first requirement classification, structured missing-decision analysis, vague-term detection, editable dependency links, adaptive clarification, a change-history lens, an editable brief, and Markdown export.

## Next priorities

### 1. Durable and secure collaboration

- Move session storage from a single-instance SQLite file to a managed persistent database.
- Add real account authentication, role-based access and team/project membership.
- Add controlled client-review links with expiry and explicit approval records.
- Keep draft, proposed, client-confirmed and superseded states distinct.

### 2. Source-document ingestion

- Accept PDF and DOCX project requests.
- Preserve page/paragraph references for extracted requirements.
- Let users open the exact source excerpt behind each requirement.
- Detect conflicts between uploaded documents and pasted requests rather than silently resolving them.

### 3. Stronger decision intelligence

- Add decision templates for common project types, always labelled as suggestions until accepted.
- Extend dependency rules with user-authored rationale and explainable impact paths.
- Measure extraction precision/recall against a curated evaluation set of synthetic and permissioned requests.
- Add regression cases for negation, contradictory dates, conflicting stakeholders, multilingual input and ambiguous quantities.

### 4. Practical delivery workflow

- Add export formats such as PDF and DOCX once document fidelity can be tested.
- Consider integrations with issue trackers and project-management tools after user demand is validated.
- Provide a versioned, side-by-side brief approval workflow.
- Add transparent estimate ranges only when they can be explained and clearly separated from client-approved scope.

## Non-goals until the core is proven

- Automatically messaging clients without user review.
- Treating AI suggestions as approved facts.
- Claiming legal, security or compliance certification.
- Generating effort, price or delivery estimates without traceable assumptions and validation.

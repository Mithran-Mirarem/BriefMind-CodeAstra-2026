# BriefMind — Round 3 judge walkthrough (5–7 minutes)

Use a synthetic request. The goal is to let a judge complete the main journey without needing the developer to explain hidden steps.

## Sample request

> Create a simple website for a local fitness studio.

This request intentionally leaves pages, required functionality, audience, content, acceptance and other decisions unresolved. It is a better dependency demonstration than the college booking example, which already states a booking capability and therefore may not have an open “Required functionality” decision.

## Demo sequence

### 1. Request intake and evidence (45–60 seconds)

- Paste the sample request and click **Analyse request**.
- Show that the original wording remains available.
- Show the website deliverable and that no specific pages or required feature set have been supplied yet.
- Show “simple” as unclear wording linked to the structured usability decision, not as a completed usability requirement.
- Point out that missing details remain visible and no conventional feature is invented as confirmed.

### 2. Dependency-aware clarification (60–90 seconds)

- Open the dependency map and read the prerequisite relationships.
- Open **Edit links** and add **Required functionality → Budget or effort constraints** as an example of a project-specific prerequisite.
- Save. Show the graph state, the budget question moving to Waiting, and the before/after dependency revision.
- Keep the relation for the remainder of this synthetic demo, or explicitly restore the original graph before answering if you prefer.
- Attempt a circular link only if sufficient time is available; show that the API rejects it and the previous valid graph remains saved.

### 3. Adaptive clarification (60–90 seconds)

- Open Clarification.
- Save the page/screen decision as a draft without selecting client confirmation.
- Show that the dependent required-functionality question remains waiting.
- Re-save the answer after marking it as client-confirmed (only in this synthetic demo scenario) and show the required-functionality question becoming ready.
- Confirm the required-functionality decision too; show Definition of done and the budget question becoming ready after their prerequisites are client-confirmed.
- Reopen the pages/screens answer and show the dependent questions becoming blocked again.

### 4. Scope Change Lens (60–90 seconds)

- Return to Overview.
- Show previous and updated answer values, status, source/provenance, affected requirement cards, deliverable rows, unresolved fields, brief changes and newly ready/blocked questions.
- Show the separate dependency-model before/after revision history.

### 5. Final brief and export (45–60 seconds)

- Open the Project brief tab.
- Confirm unresolved items still read “To be confirmed”.
- Save a small title or overview edit.
- Export Markdown and open it to show the dependency and change history sections.

## Closing statement

“BriefMind helps people turn a rough client request into a reviewable project scope. It preserves source evidence, makes prerequisites explicit, distinguishes draft assumptions from client-confirmed answers, and records how clarification changes the brief. It does not silently decide what the client meant.”

## Demo discipline

- Do not mark a hypothetical answer client-confirmed unless you clearly explain that it is simulated for demonstration.
- Do not claim Gemini is active unless the deployed `/api/health` confirms it and the request has been tested with the configured key.
- Do not show a stale deployment or present local-only code as live.

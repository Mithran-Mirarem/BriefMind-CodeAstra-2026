# BriefMind — 5-minute Judge Demonstration

## Before the demo

- Start the application and open the public deployed URL (or `http://127.0.0.1:8000` locally).
- Use a synthetic sample request. Do not paste confidential client information.
- Keep `/api/health` and `/docs` available if a judge asks about the backend.

## Demo script

### 1. Show the problem (30 seconds)

Paste:

> Build a modern website for my fitness studio quickly. It should help customers learn about classes and contact us.

Explain that “modern” and “quickly” are not measurable specifications. The request does explicitly mention customers, class information and a contact/enquiry capability; page count, content ownership, exact delivery date and acceptance conditions still need clarification.

### 2. Run the analysis (60 seconds)

Click **Analyse request**. Show:

- Original request preserved next to the review.
- Website identified as an explicit deliverable.
- “Modern” and “quickly” flagged as Unclear with exact highlighted source words.
- “Customers” recognised as the intended audience.
- Class information and contact/enquiry capability recognised as explicit features.
- Missing decisions shown separately, with vague-term prompts linked to the corresponding design/timeline clarification rather than duplicated.
- Completeness map presented as coverage, not an approval score.

### 3. Demonstrate Requirement DNA (45 seconds)

Open the requirement cards. Filter Confirmed, Unclear and Missing. Explain that the source phrase is shown for Confirmed/Unclear; Missing items do not receive invented evidence.

### 4. Demonstrate decision dependencies (30 seconds)

Show the dependency map. Explain that the links are proposed relationships and can guide question order; they are not requirements asserted about the client project.

### 5. Demonstrate adaptive clarification (60 seconds)

Open **Clarification**. Save an answer without selecting the client-confirmed checkbox. Show that the question remains open and pending. Then, using a genuinely client-provided answer in the demo scenario, select the confirmation checkbox and save. Explain that only this explicit confirmation closes the question. Show the confirmed-answer list and, if needed, reopen one answer to demonstrate how the Scope Change Lens removes the prior confirmation and returns it to pending status.

### 6. Demonstrate Scope Change Lens (30 seconds)

Return to **Overview** and show the previous answer, updated answer, confirmation state and affected areas.

### 7. Show the final brief (45 seconds)

Open **Project brief**. Edit the title or overview and save. Show the deliverables checklist, To be confirmed items and client questions. Copy or export the Markdown brief.

## Closing line

“BriefMind does not guess what the client meant. It shows what was said, what is still unclear, which decisions need attention, and creates an editable brief that keeps unresolved information visible.”

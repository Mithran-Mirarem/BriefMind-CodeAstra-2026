from backend.app.engine import analyze_request, apply_answer


def test_vague_terms_and_missing_fields_are_detected():
    text = "Build a modern website for my fitness studio quickly."
    result = analyze_request(text)
    assert any(x["term"] == "modern" for x in result["vague_terms"])
    assert any(x["term"] == "quickly" for x in result["vague_terms"])
    assert any(x["status"] == "Confirmed" and x["text"] == "Website" for x in result["items"])
    assert any(x["title"] == "Pages or screens" for x in result["missing_decisions"])
    assert any(x["title"] == "Definition of done" for x in result["missing_decisions"])


def test_assumed_features_are_not_marked_confirmed():
    result = analyze_request("Build an e-commerce website for my clothing business.")
    confirmed_text = " ".join(x["text"].lower() for x in result["items"] if x["status"] == "Confirmed")
    assert "shopping cart" not in confirmed_text
    assert "payment processing" not in confirmed_text
    assert "admin dashboard" not in confirmed_text


def test_explicit_features_and_deadline_are_evidence_linked():
    text = "Develop a mobile app with login, payment gateway and order tracking. Deliver within 6 weeks."
    result = analyze_request(text)
    confirmed = [x for x in result["items"] if x["status"] == "Confirmed"]
    assert any(x["text"] == "user authentication" for x in confirmed)
    assert any(x["text"] == "payment processing" for x in confirmed)
    assert any(x["text"] == "order tracking" for x in confirmed)
    assert any("6 weeks" in x["text"] for x in confirmed)
    assert all(x["source_quote"] and x["source_quote"].casefold() in text.casefold() for x in confirmed if x["provenance"] == "original_request")


def test_draft_answer_does_not_close_question_but_client_confirmation_does():
    result = analyze_request("Build a website for my business.")
    decision = next(d for d in result["missing_decisions"] if d["key"] == "pages")
    result = apply_answer(result, decision["id"], "Five pages", False)
    updated = next(d for d in result["missing_decisions"] if d["key"] == "pages")
    assert updated["answered"] is True
    assert updated["client_confirmed"] is False
    assert any(q["decision_id"] == decision["id"] for q in result["questions"])
    result = apply_answer(result, decision["id"], "Five pages", True)
    updated = next(d for d in result["missing_decisions"] if d["key"] == "pages")
    assert updated["client_confirmed"] is True
    assert not any(q["decision_id"] == decision["id"] for q in result["questions"])
    assert not any(x["text"] == "Pages or screens" and x["status"] == "Missing" for x in result["items"])
    assert any(x["text"] == "Pages or screens: Five pages" and x["status"] == "Confirmed" for x in result["items"])
    assert result["change_log"][0]["decision"] == "Pages or screens"
    assert "Deliverables checklist" in result["change_log"][0]["affected_areas"]


def test_ecommerce_request_extracts_only_explicit_features_and_source_evidence():
    text = "Develop an online store for handmade products with product listings, shopping cart, online payments, order tracking and an admin dashboard. The client will provide product images. Deliver within 8 weeks."
    result = analyze_request(text)
    confirmed = [x for x in result["items"] if x["status"] == "Confirmed" and x["provenance"] == "original_request"]
    assert all(x["source_quote"] and x["source_quote"].casefold() in text.casefold() for x in confirmed)
    labels = {x["text"] for x in confirmed}
    assert "shopping cart" in labels
    assert "payment processing" in labels
    assert "order tracking" in labels
    assert "admin dashboard" in labels
    assert not any(x["text"] == "reporting and analytics" for x in confirmed)
    assert any("client will provide product images" in x["text"].lower() for x in confirmed if x["category"] == "Responsibility")


def test_explicit_audience_is_not_reported_as_missing_for_college_app():
    text = "Create a mobile app for college students to book campus facilities. It should be simple and secure, and launch in 6 weeks."
    result = analyze_request(text)
    assert not any(x["key"] == "audience" for x in result["missing_decisions"])
    users = next(x for x in result["completeness"] if x["name"] == "Users")
    assert users["complete"] is True
    assert any(x["text"] == "Target users: college students" and x["category"] == "Users" and x["status"] == "Confirmed" for x in result["items"])
    assert any(x["text"] == "booking or scheduling" and x["status"] == "Confirmed" for x in result["items"])
    assert not any(x["key"] == "features" for x in result["missing_decisions"])


def test_customers_mentioned_as_intended_users_are_recognised():
    text = "Build a modern website for my fitness studio quickly. It should help customers learn about classes and contact us."
    result = analyze_request(text)
    assert not any(x["key"] == "audience" for x in result["missing_decisions"])
    assert next(x for x in result["completeness"] if x["name"] == "Users")["complete"] is True
    assert any(x["text"] == "Target users: customers" and x["category"] == "Users" for x in result["items"])


def test_composite_sentence_is_not_duplicated_as_explicit_requirement():
    text = "Build a modern website for my fitness studio quickly. It should help customers learn about classes and contact us."
    result = analyze_request(text)
    assert any(x["text"] == "contact or enquiry capability" for x in result["items"])
    assert any(x["text"] == "class or service information" for x in result["items"])
    assert not any(x["category"] == "Explicit requirement" and x["text"].startswith("It should help customers") for x in result["items"])


def test_vague_term_questions_do_not_duplicate_structured_gaps():
    result = analyze_request("Build a modern website quickly for a bakery.")
    questions = [q["question"] for q in result["questions"]]
    assert sum("delivery date" in q.lower() for q in questions) == 1
    assert sum("reference websites" in q.lower() or "design principles" in q.lower() for q in questions) == 1
    assert len({_question.casefold() for _question in questions}) == len(questions)


def test_feature_evidence_quotes_are_exact_matched_phrases_not_mid_word_slices():
    text = "Develop an online store with product listings, shopping cart and online payments."
    result = analyze_request(text)
    feature_items = [x for x in result["items"] if x["category"] == "Feature"]
    assert feature_items
    assert all(x["source_quote"] and x["source_quote"].casefold() in text.casefold() for x in feature_items)
    assert any(x["source_quote"].casefold() == "payments" for x in feature_items)
    assert all(not x["source_quote"].startswith("...") for x in feature_items)


def test_changing_client_confirmed_answer_back_to_draft_removes_confirmed_artifact():
    result = analyze_request("Build a website for my business.")
    decision = next(d for d in result["missing_decisions"] if d["key"] == "pages")
    did = decision["id"]
    result = apply_answer(result, did, "Five pages", True)
    assert any(x["id"] == f"clar-{did}" and x["status"] == "Confirmed" for x in result["items"])
    assert "Pages or screens" not in result["brief"]["unresolved_fields"]
    result = apply_answer(result, did, "Maybe five pages", False)
    assert not any(x["id"] == f"clar-{did}" for x in result["items"])
    assert any(x["text"] == "Pages or screens" and x["status"] == "Missing" for x in result["items"])
    assert "Pages or screens" in result["brief"]["unresolved_fields"]
    assert any(q["decision_id"] == did for q in result["questions"])
    assert next(x for x in result["completeness"] if x["name"] == "Acceptance")["complete"] is False


def test_client_confirmed_answers_sync_brief_and_checklist_without_duplicates():
    result = analyze_request("Build a website for my business.")
    decision = next(d for d in result["missing_decisions"] if d["key"] == "acceptance")
    result = apply_answer(result, decision["id"], "All required pages work on mobile and desktop.", True)
    assert result["brief"]["acceptance_criteria"] == ["All required pages work on mobile and desktop."]
    assert "Definition of done" not in result["brief"]["unresolved_fields"]
    texts = [x["text"] for x in result["deliverables"]]
    assert len(texts) == len(set(t.casefold() for t in texts))


def test_overview_is_a_readable_summary_not_a_join_of_duplicate_labels():
    fitness = analyze_request("Build a modern website for my fitness studio quickly. It should help customers learn about classes and contact us.")
    assert fitness["brief"]["overview"].startswith("Proposed deliverable: Website.")
    assert "contact or enquiry capability" in fitness["brief"]["overview"]
    assert "class or service information" in fitness["brief"]["overview"]
    assert "Website contact or enquiry capability class" not in fitness["brief"]["overview"]


def test_vague_terms_link_to_existing_structured_clarification():
    result = analyze_request("Build a modern website quickly for a bakery.")
    by_term = {v["term"]: v for v in result["vague_terms"]}
    assert by_term["modern"]["linked_decision"]["title"] == "Design references and criteria"
    assert by_term["quickly"]["linked_decision"]["title"] == "Timeline and milestones"


def test_responsibility_and_deadline_sentences_are_not_repeated_as_explicit_requirements():
    text = "Develop an online store. The client will provide product images. Deliver within 8 weeks."
    result = analyze_request(text)
    explicit = [x["text"] for x in result["items"] if x["category"] == "Explicit requirement"]
    assert "The client will provide product images." not in explicit
    assert "Deliver within 8 weeks." not in explicit
    assert any(x["category"] == "Responsibility" for x in result["items"])
    assert any(x["category"] == "Constraint" for x in result["items"])

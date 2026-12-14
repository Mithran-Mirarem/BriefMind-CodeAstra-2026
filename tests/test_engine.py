from backend.app.engine import analyze_request, apply_answer, apply_dependency_edges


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


def _decision_by_key(analysis, key):
    return next(d for d in analysis["missing_decisions"] if d["key"] == key)


def _question_by_decision(analysis, decision_id):
    return next(q for q in analysis["questions"] if q["decision_id"] == decision_id)


def test_dependency_graph_orders_prerequisites_and_marks_blocked_decisions():
    result = analyze_request("Build a website for my business.")
    pages = _decision_by_key(result, "pages")
    features = _decision_by_key(result, "features")
    acceptance = _decision_by_key(result, "acceptance")

    assert result["dependency_graph"]["is_acyclic"] is True
    assert {"from": pages["id"], "to": features["id"], "label": "prerequisite", "source": "catalog"} in result["dependency_graph"]["edges"]
    assert _question_by_decision(result, pages["id"])["ready"] is True
    assert _question_by_decision(result, features["id"])["ready"] is False
    assert _question_by_decision(result, features["id"])["blocked_by"] == ["Pages or screens"]
    assert _question_by_decision(result, acceptance["id"])["blocked_by"] == ["Required functionality", "Pages or screens"]
    assert _question_by_decision(result, pages["id"])["order"] < _question_by_decision(result, features["id"])["order"]


def test_draft_prerequisite_does_not_unblock_but_client_confirmation_does():
    result = analyze_request("Build a website for my business.")
    pages = _decision_by_key(result, "pages")
    features = _decision_by_key(result, "features")
    acceptance = _decision_by_key(result, "acceptance")

    result = apply_answer(result, pages["id"], "Five pages", False)
    assert _question_by_decision(result, features["id"])["ready"] is False
    assert _question_by_decision(result, features["id"])["blocked_by"] == ["Pages or screens"]
    assert _question_by_decision(result, pages["id"])["status"] == "Draft answer saved — client confirmation pending"

    result = apply_answer(result, pages["id"], "Five pages", True)
    assert _question_by_decision(result, features["id"])["ready"] is True
    assert _question_by_decision(result, acceptance["id"])["blocked_by"] == ["Required functionality"]
    assert "Required functionality" in result["change_log"][0]["scope_diff"]["newly_ready_questions"] or _question_by_decision(result, features["id"])["question"] in result["change_log"][0]["scope_diff"]["newly_ready_questions"]


def test_custom_dependency_links_replace_defaults_and_recalculate_question_order():
    result = analyze_request("Build a website for my business.")
    audience = _decision_by_key(result, "audience")
    pages = _decision_by_key(result, "pages")
    features = _decision_by_key(result, "features")

    result = apply_dependency_edges(result, [
        {"from": audience["id"], "to": pages["id"]},
        {"from": pages["id"], "to": features["id"]},
        {"from": pages["id"], "to": features["id"]},  # duplicate is safely normalised
    ])
    assert result["dependency_graph"]["customized"] is True
    assert len(result["dependency_graph"]["edges"]) == 2
    assert _question_by_decision(result, pages["id"])["blocked_by"] == ["Target users"]
    assert _question_by_decision(result, features["id"])["blocked_by"] == ["Pages or screens"]
    assert _question_by_decision(result, audience["id"])["order"] < _question_by_decision(result, pages["id"])["order"] < _question_by_decision(result, features["id"])["order"]


def test_dependency_cycle_is_rejected_without_mutating_existing_graph():
    result = analyze_request("Build a website for my business.")
    pages = _decision_by_key(result, "pages")
    features = _decision_by_key(result, "features")
    original_edges = result["dependency_graph"]["edges"][:]

    try:
        apply_dependency_edges(result, [
            {"from": pages["id"], "to": features["id"]},
            {"from": features["id"], "to": pages["id"]},
        ])
        assert False, "A dependency cycle should have been rejected."
    except ValueError as exc:
        assert "cycle" in str(exc).lower()
    assert result["dependency_graph"]["edges"] == original_edges


def test_reopening_a_confirmed_prerequisite_reblocks_downstream_questions():
    result = analyze_request("Build a website for my business.")
    pages = _decision_by_key(result, "pages")
    features = _decision_by_key(result, "features")

    result = apply_answer(result, pages["id"], "Five pages", True)
    assert _question_by_decision(result, features["id"])["ready"] is True

    result = apply_answer(result, pages["id"], "Need to confirm the pages", False)
    assert _question_by_decision(result, features["id"])["ready"] is False
    assert _question_by_decision(result, features["id"])["blocked_by"] == ["Pages or screens"]
    assert _question_by_decision(result, pages["id"])["ready"] is True


def test_scope_change_lens_records_before_after_requirements_deliverables_and_unblocked_questions():
    result = analyze_request("Build a website for my business.")
    pages = _decision_by_key(result, "pages")
    features = _decision_by_key(result, "features")
    result = apply_answer(result, pages["id"], "Five pages", True)

    event = result["change_log"][0]
    diff = event["scope_diff"]
    assert event["previous_status"] == "Missing"
    assert event["new_status"] == "Confirmed"
    assert diff["before"]["requirements"] != diff["after"]["requirements"]
    assert diff["before"]["deliverables"] != diff["after"]["deliverables"]
    assert "Requirement cards" in diff["affected_areas"]
    assert "Deliverables checklist" in diff["affected_areas"]
    assert "Project brief" in diff["affected_areas"]
    assert _question_by_decision(result, features["id"])["question"] in diff["newly_ready_questions"]
    assert set(diff["downstream_decisions"]) == {
        "Definition of done", "Required functionality", "Content and assets",
        "Timeline and milestones", "External integrations", "Responsibilities and approvals",
        "Usability and accessibility expectations"
    }
    assert diff["impact_summary"]


def test_duplicate_answer_is_idempotent_and_does_not_create_a_second_revision():
    result = analyze_request("Build a website for my business.")
    pages = _decision_by_key(result, "pages")
    result = apply_answer(result, pages["id"], "Five pages", True)
    first_log = result["change_log"][:]
    result = apply_answer(result, pages["id"], "Five pages", True)
    assert result["change_log"] == first_log
    assert len(result["change_log"]) == 1


def test_vague_security_usability_reliability_terms_link_to_saveable_decisions():
    text = "Build a simple, secure, robust and scalable website for customers with seamless integrations."
    result = analyze_request(text)
    missing_by_key = {decision["key"]: decision for decision in result["missing_decisions"]}
    vague_by_term = {item["term"]: item for item in result["vague_terms"]}

    expected = {
        "simple": "usability",
        "secure": "security",
        "robust": "reliability",
        "scalable": "reliability",
    }
    for term, decision_key in expected.items():
        assert term in vague_by_term
        assert decision_key in missing_by_key
        assert vague_by_term[term]["linked_decision"]["id"] == missing_by_key[decision_key]["id"]
        assert vague_by_term[term]["linked_decision"]["status"] == "open"
    # Explicitly naming integrations closes that decision, so the vague word links to a covered topic.
    assert vague_by_term["seamless"]["linked_decision"]["status"] == "covered"

    valid_decision_ids = {decision["id"] for decision in result["missing_decisions"]}
    assert all(question["decision_id"] in valid_decision_ids for question in result["questions"])


def test_explicit_usability_security_and_reliability_criteria_close_their_gaps():
    text = (
        "Build a secure and robust website for customers with defined usability requirements and WCAG accessibility standards. "
        "Include encryption, MFA and role-based access security requirements. "
        "Meet 99.9% uptime and support 200 concurrent users."
    )
    result = analyze_request(text)
    missing_keys = {decision["key"] for decision in result["missing_decisions"]}
    completeness = {item["name"]: item["complete"] for item in result["completeness"]}

    assert "usability" not in missing_keys
    assert "security" not in missing_keys
    assert "reliability" not in missing_keys
    assert completeness["Usability"] is True
    assert completeness["Security"] is True
    assert completeness["Reliability"] is True

    vague_by_term = {item["term"]: item for item in result["vague_terms"]}
    assert vague_by_term["secure"]["linked_decision"]["status"] == "covered"
    assert vague_by_term["robust"]["linked_decision"]["status"] == "covered"



def test_integrations_coverage_is_false_when_absent_and_true_when_explicit():
    absent = analyze_request("Build an online store with product listings and order tracking.")
    assert next(x for x in absent["completeness"] if x["name"] == "Integrations")["complete"] is False
    explicit = analyze_request("Build an online store and integrate Stripe for online payments.")
    assert next(x for x in explicit["completeness"] if x["name"] == "Integrations")["complete"] is True

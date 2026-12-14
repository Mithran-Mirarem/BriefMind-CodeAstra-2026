import pytest
from fastapi.testclient import TestClient
import backend.app.storage as storage_module
from backend.app.main import app

TOKEN_A = "a" * 36
TOKEN_B = "b" * 36
HEADERS_A = {"X-Workspace-Token": TOKEN_A}
HEADERS_B = {"X-Workspace-Token": TOKEN_B}


@pytest.fixture(autouse=True)
def isolated_test_database(tmp_path, monkeypatch):
    """Give every API test a clean SQLite database and avoid cross-test leakage."""
    monkeypatch.setattr(storage_module, "DB_PATH", tmp_path / "briefmind-test.db")


def test_health_endpoint():
    with TestClient(app) as client:
        response=client.get('/api/health')
        assert response.status_code==200
        assert client.get('/api/sessions').status_code==422
        assert response.json()['status']=='ok'


def test_health_identifies_round3_release_version():
    with TestClient(app) as client:
        response = client.get("/api/health")
        assert response.status_code == 200
        assert response.json()["version"] == "1.4.0"
        assert response.json()["release_stage"] == "codeastra-round3"
        assert response.json()["round3_workflow"] is True


def test_full_analysis_workflow_and_workspace_isolation():
    with TestClient(app) as client:
        response=client.post('/api/analyze',headers=HEADERS_A,json={"request_text":"Build a modern website for a bakery quickly.","use_ai":False})
        assert response.status_code==200
        data=response.json()
        sid=data['session_id']
        assert data['analysis']['original_request'].startswith('Build a modern website')
        assert len(data['analysis']['missing_decisions'])>0
        assert client.get(f'/api/sessions/{sid}',headers=HEADERS_A).status_code==200
        assert client.get(f'/api/sessions/{sid}',headers=HEADERS_B).status_code==404
        assert client.get('/api/sessions',headers=HEADERS_A).json()['sessions']
        assert client.get('/api/sessions',headers=HEADERS_B).json()['sessions']==[]
        assert client.get(f'/api/sessions/{sid}/export',headers=HEADERS_A).status_code==200
        page=client.get('/')
        assert page.status_code==200 and 'BriefMind' in page.text
        assert client.get('/assets/app.js').status_code==200
        decision=next(d for d in data['analysis']['missing_decisions'] if d['key']=='pages')
        answer=client.post(f'/api/sessions/{sid}/answers',headers=HEADERS_A,json={"decision_id":decision['id'],"answer":"Five pages: Home, About, Services, Contact and FAQ.","client_confirmed":True})
        assert answer.status_code==200
        updated=client.get(f'/api/sessions/{sid}',headers=HEADERS_A).json()
        assert any(c['decision']=='Pages or screens' for c in updated['analysis']['change_log'])
        assert 'Pages or screens' not in updated['brief']['unresolved_fields']
        saved=client.put(f'/api/sessions/{sid}/brief',headers=HEADERS_A,json={"title":"Bakery website brief","overview":"An edited project overview.","objectives":["Website"],"confirmed_requirements":["Website"],"constraints":[],"responsibilities":[],"acceptance_criteria":["To be confirmed"]})
        assert saved.status_code==200
        reloaded=client.get(f'/api/sessions/{sid}',headers=HEADERS_A).json()
        assert reloaded['brief']['unresolved_fields']==updated['brief']['unresolved_fields']
        assert client.delete(f'/api/sessions/{sid}',headers=HEADERS_B).status_code==404
        assert client.delete(f'/api/sessions/{sid}',headers=HEADERS_A).status_code==200


def test_reverting_confirmed_answer_reopens_gap_and_export_updates_brief():
    with TestClient(app) as client:
        response=client.post('/api/analyze',headers=HEADERS_A,json={"request_text":"Build a website for my business.","use_ai":False})
        assert response.status_code==200
        sid=response.json()['session_id']
        decision=next(d for d in response.json()['analysis']['missing_decisions'] if d['key']=='acceptance')
        confirmed=client.post(f'/api/sessions/{sid}/answers',headers=HEADERS_A,json={"decision_id":decision['id'],"answer":"Client accepts after all pages pass testing.","client_confirmed":True})
        assert confirmed.status_code==200
        downgraded=client.post(f'/api/sessions/{sid}/answers',headers=HEADERS_A,json={"decision_id":decision['id'],"answer":"Draft: client to define acceptance.","client_confirmed":False})
        assert downgraded.status_code==200
        saved=client.get(f'/api/sessions/{sid}',headers=HEADERS_A).json()
        assert 'Definition of done' in saved['brief']['unresolved_fields']
        assert saved['brief']['acceptance_criteria']==["To be confirmed — client acceptance conditions have not been specified."]
        exported=client.get(f'/api/sessions/{sid}/export',headers=HEADERS_A)
        assert exported.status_code==200
        assert 'Definition of done' in exported.text
        # Draft content belongs in the explicit change audit, not in the current confirmed brief.
        assert 'Updated answer: Draft: client to define acceptance.' in exported.text
        assert '## Acceptance criteria\n- To be confirmed — client acceptance conditions have not been specified.' in exported.text
        assert '## Confirmed requirements\n- Draft: client to define acceptance.' not in exported.text


def test_initial_export_uses_project_title_without_brief_editor_save():
    with TestClient(app) as client:
        response=client.post('/api/analyze',headers=HEADERS_A,json={"request_text":"Build a website for a bakery with contact information.","use_ai":False})
        assert response.status_code==200
        sid=response.json()['session_id']
        title=response.json()['title']
        exported=client.get(f'/api/sessions/{sid}/export',headers=HEADERS_A)
        assert exported.status_code==200
        assert exported.text.startswith(f"# {title}")


def test_blank_answer_is_rejected():
    with TestClient(app) as client:
        response=client.post('/api/analyze',headers=HEADERS_A,json={"request_text":"Build a website for my business.","use_ai":False})
        sid=response.json()['session_id']
        decision=next(d for d in response.json()['analysis']['missing_decisions'] if d['key']=='pages')
        bad=client.post(f'/api/sessions/{sid}/answers',headers=HEADERS_A,json={"decision_id":decision['id'],"answer":"   ","client_confirmed":False})
        assert bad.status_code==422


def test_dependency_api_saves_links_reorders_questions_and_exports_dependency_history():
    with TestClient(app) as client:
        response = client.post('/api/analyze', headers=HEADERS_A, json={"request_text":"Build a website for my business.","use_ai":False})
        assert response.status_code == 200
        sid = response.json()['session_id']
        analysis = response.json()['analysis']
        pages = next(d for d in analysis['missing_decisions'] if d['key'] == 'pages')
        features = next(d for d in analysis['missing_decisions'] if d['key'] == 'features')
        audience = next(d for d in analysis['missing_decisions'] if d['key'] == 'audience')

        saved = client.put(f'/api/sessions/{sid}/dependencies', headers=HEADERS_A, json={"edges":[
            {"from": audience['id'], "to": pages['id']},
            {"from": pages['id'], "to": features['id']},
        ]})
        assert saved.status_code == 200
        assert saved.json()['changed'] is True
        graph = saved.json()['analysis']['dependency_graph']
        assert graph['customized'] is True
        assert len(graph['edges']) == 2
        questions = {q['decision_id']: q for q in saved.json()['analysis']['questions']}
        assert questions[pages['id']]['blocked_by'] == ['Target users']
        assert questions[features['id']]['blocked_by'] == ['Pages or screens']

        exported = client.get(f'/api/sessions/{sid}/export', headers=HEADERS_A)
        assert exported.status_code == 200
        assert 'Decision dependencies' in exported.text
        assert 'Target users → Pages or screens' in exported.text
        assert 'Dependency model change history' in exported.text


def test_dependency_api_rejects_cycles_and_unknown_decision_ids():
    with TestClient(app) as client:
        response = client.post('/api/analyze', headers=HEADERS_A, json={"request_text":"Build a website for my business.","use_ai":False})
        sid = response.json()['session_id']
        decisions = response.json()['analysis']['missing_decisions']
        pages = next(d for d in decisions if d['key'] == 'pages')
        features = next(d for d in decisions if d['key'] == 'features')

        cycle = client.put(f'/api/sessions/{sid}/dependencies', headers=HEADERS_A, json={"edges":[
            {"from": pages['id'], "to": features['id']},
            {"from": features['id'], "to": pages['id']},
        ]})
        assert cycle.status_code == 422
        assert 'cycle' in cycle.json()['detail'].lower()

        unknown = client.put(f'/api/sessions/{sid}/dependencies', headers=HEADERS_A, json={"edges":[
            {"from": "gap-does-not-exist", "to": features['id']},
        ]})
        assert unknown.status_code == 422


def test_repeated_answer_submission_does_not_duplicate_scope_history():
    with TestClient(app) as client:
        response = client.post('/api/analyze', headers=HEADERS_A, json={"request_text":"Build a website for my business.","use_ai":False})
        sid = response.json()['session_id']
        pages = next(d for d in response.json()['analysis']['missing_decisions'] if d['key'] == 'pages')
        payload = {"decision_id": pages['id'], "answer": "Five pages", "client_confirmed": True}
        first = client.post(f'/api/sessions/{sid}/answers', headers=HEADERS_A, json=payload)
        second = client.post(f'/api/sessions/{sid}/answers', headers=HEADERS_A, json=payload)
        assert first.status_code == second.status_code == 200
        assert first.json()['changed'] is True
        assert second.json()['changed'] is False
        assert len(second.json()['analysis']['change_log']) == 1


def test_concurrent_duplicate_answer_requests_are_serialized_and_idempotent():
    from concurrent.futures import ThreadPoolExecutor

    with TestClient(app) as client:
        response = client.post('/api/analyze', headers=HEADERS_A, json={"request_text":"Build a website for my business.","use_ai":False})
        assert response.status_code == 200
        sid = response.json()['session_id']
        pages = next(d for d in response.json()['analysis']['missing_decisions'] if d['key'] == 'pages')
        payload = {"decision_id": pages['id'], "answer": "Five pages", "client_confirmed": True}

        def submit_same_answer(_):
            return client.post(f'/api/sessions/{sid}/answers', headers=HEADERS_A, json=payload)

        with ThreadPoolExecutor(max_workers=6) as pool:
            responses = list(pool.map(submit_same_answer, range(6)))
        assert all(item.status_code == 200 for item in responses)
        assert sum(1 for item in responses if item.json()['changed']) == 1
        final = client.get(f'/api/sessions/{sid}', headers=HEADERS_A).json()
        assert len(final['analysis']['change_log']) == 1


def test_dependency_change_history_is_persisted_and_included_in_export():
    with TestClient(app) as client:
        response = client.post('/api/analyze', headers=HEADERS_A, json={"request_text":"Build a website for my business.","use_ai":False})
        sid = response.json()['session_id']
        decisions = response.json()['analysis']['missing_decisions']
        pages = next(d for d in decisions if d['key'] == 'pages')
        features = next(d for d in decisions if d['key'] == 'features')
        audience = next(d for d in decisions if d['key'] == 'audience')
        update = client.put(f'/api/sessions/{sid}/dependencies', headers=HEADERS_A, json={"edges":[
            {"from": audience['id'], "to": pages['id']},
            {"from": pages['id'], "to": features['id']},
        ]})
        assert update.status_code == 200
        stored = client.get(f'/api/sessions/{sid}', headers=HEADERS_A).json()
        assert len(stored['analysis']['dependency_log']) == 1
        exported = client.get(f'/api/sessions/{sid}/export', headers=HEADERS_A)
        assert 'Dependency model change history' in exported.text
        assert 'Target users → Pages or screens' in exported.text


def test_analyze_rejects_short_and_whitespace_only_requests():
    with TestClient(app) as client:
        short = client.post('/api/analyze', headers=HEADERS_A, json={"request_text":"brief text","use_ai":False})
        whitespace = client.post('/api/analyze', headers=HEADERS_A, json={"request_text":"            ","use_ai":False})
        assert short.status_code == 422
        assert whitespace.status_code == 422


def test_unknown_decisions_and_invalid_workspace_tokens_are_rejected():
    with TestClient(app) as client:
        invalid_token = client.get('/api/sessions', headers={"X-Workspace-Token":"too-short"})
        assert invalid_token.status_code == 401
        response = client.post('/api/analyze', headers=HEADERS_A, json={"request_text":"Build a website for my business.","use_ai":False})
        sid = response.json()['session_id']
        unknown = client.post(f'/api/sessions/{sid}/answers', headers=HEADERS_A, json={"decision_id":"gap-not-real","answer":"Five pages","client_confirmed":True})
        assert unknown.status_code == 404


def test_scope_change_export_contains_full_before_after_snapshots_and_transitive_impact():
    with TestClient(app) as client:
        response = client.post('/api/analyze', headers=HEADERS_A, json={
            "request_text": "Build a website for my business.", "use_ai": False
        })
        assert response.status_code == 200
        sid = response.json()['session_id']
        pages = next(d for d in response.json()['analysis']['missing_decisions'] if d['key'] == 'pages')
        saved = client.post(f'/api/sessions/{sid}/answers', headers=HEADERS_A, json={
            "decision_id": pages['id'], "answer": "Five pages", "client_confirmed": True
        })
        assert saved.status_code == 200
        exported = client.get(f'/api/sessions/{sid}/export', headers=HEADERS_A)
        assert exported.status_code == 200
        assert 'Previous answer: No answer recorded' in exported.text
        assert 'Updated answer: Five pages' in exported.text
        assert '#### Before snapshot' in exported.text
        assert '#### After snapshot' in exported.text
        assert 'Requirement cards' in exported.text
        assert 'Deliverables' in exported.text
        assert 'Newly ready questions:' in exported.text
        assert 'Timeline and milestones' in exported.text
        assert 'Responsibilities and approvals' in exported.text



def test_optional_gemini_suggestions_remain_advisory_and_never_enter_confirmed_requirement_dna(monkeypatch):
    import asyncio
    import backend.app.main as main_module

    async def fake_gemini(_request_text, _local_analysis):
        return {
            "summary": "Possible additional requirement to review.",
            "model": "test-model",
            "suggestions": [{
                "text": "Consider an admin reporting view",
                "status": "Unclear",
                "category": "Feature",
                "source_quote": None,
                "explanation": "This is not stated in the original request.",
                "priority": "Low",
            }],
        }

    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-a-real-secret")
    monkeypatch.setattr(main_module, "enhance_with_gemini", fake_gemini)
    with TestClient(app) as client:
        response = client.post(
            "/api/analyze",
            headers=HEADERS_A,
            json={"request_text": "Build a website for a local bakery.", "use_ai": True},
        )
    assert response.status_code == 200
    data = response.json()
    assert data["ai_status"] == "gemini_advisory"
    assert data["analysis"]["ai_suggestions"][0]["text"] == "Consider an admin reporting view"
    assert not any(item["text"] == "Consider an admin reporting view" for item in data["analysis"]["items"])
    assert not any(item.get("provenance") == "gemini_suggestion" and item.get("status") == "Confirmed" for item in data["analysis"]["items"])


def test_user_edited_brief_survives_later_answers_and_appears_in_scope_snapshot_and_export():
    text = "Create a mobile app for college students to book campus facilities. It should be simple and secure, and launch in 6 weeks."
    with TestClient(app) as client:
        created = client.post("/api/analyze", headers=HEADERS_A, json={"request_text": text, "use_ai": False})
        assert created.status_code == 200
        sid = created.json()["session_id"]
        security = next(d for d in created.json()["analysis"]["missing_decisions"] if d["key"] == "security")

        saved = client.put(f"/api/sessions/{sid}/brief", headers=HEADERS_A, json={
            "title": "College Facility Booking — Reviewed Draft",
            "overview": "Human-edited overview retained across future decision updates.",
            "objectives": ["Mobile application", "Custom participant objective"],
            "confirmed_requirements": ["Mobile application", "Custom participant objective"],
            "constraints": ["Launch within 6 weeks"],
            "responsibilities": ["College IT team supplies test accounts"],
            "acceptance_criteria": ["To be confirmed — client acceptance conditions have not been specified.", "Accessibility reviewed by student representatives"],
        })
        assert saved.status_code == 200

        answered = client.post(f"/api/sessions/{sid}/answers", headers=HEADERS_A, json={
            "decision_id": security["id"],
            "answer": "Student personal data is encrypted in transit and at rest; role-based access is required.",
            "client_confirmed": True,
        })
        assert answered.status_code == 200
        reloaded = client.get(f"/api/sessions/{sid}", headers=HEADERS_A).json()
        assert reloaded["brief"]["title"] == "College Facility Booking — Reviewed Draft"
        assert reloaded["brief"]["overview"] == "Human-edited overview retained across future decision updates."
        assert "Custom participant objective" in reloaded["brief"]["confirmed_requirements"]
        assert "College IT team supplies test accounts" in reloaded["brief"]["responsibilities"]
        assert "Accessibility reviewed by student representatives" in reloaded["brief"]["acceptance_criteria"]

        diff = reloaded["analysis"]["change_log"][0]["scope_diff"]
        assert "Project brief" in diff["affected_areas"]
        assert "Custom participant objective" in diff["after"]["brief_sections"]["confirmed_requirements"]
        exported = client.get(f"/api/sessions/{sid}/export", headers=HEADERS_A)
        assert exported.status_code == 200
        assert "College Facility Booking — Reviewed Draft" in exported.text
        assert "Human-edited overview retained across future decision updates." in exported.text
        assert "College IT team supplies test accounts" in exported.text


def test_saving_the_existing_dependency_graph_is_idempotent():
    with TestClient(app) as client:
        created = client.post("/api/analyze", headers=HEADERS_A, json={"request_text": "Build a website for a local business.", "use_ai": False})
        sid = created.json()["session_id"]
        edges = created.json()["analysis"]["dependency_graph"]["edges"]
        saved = client.put(f"/api/sessions/{sid}/dependencies", headers=HEADERS_A, json={"edges": edges})
        assert saved.status_code == 200
        assert saved.json()["changed"] is False
        assert saved.json()["analysis"].get("dependency_log", []) == []
        assert saved.json()["analysis"]["dependency_graph"]["customized"] is False


def test_integrations_are_included_in_completeness_coverage_and_explicit_integration_closes_gap():
    with TestClient(app) as client:
        plain = client.post("/api/analyze", headers=HEADERS_A, json={"request_text": "Build an online store for handmade products with product listings and order tracking.", "use_ai": False})
        plain_coverage = {row["name"]: row["complete"] for row in plain.json()["analysis"]["completeness"]}
        assert "Integrations" in plain_coverage
        assert plain_coverage["Integrations"] is False

        explicit = client.post("/api/analyze", headers=HEADERS_B, json={"request_text": "Build an online store with product listings and integrate Stripe for online payments.", "use_ai": False})
        explicit_coverage = {row["name"]: row["complete"] for row in explicit.json()["analysis"]["completeness"]}
        assert explicit_coverage["Integrations"] is True
        assert not any(d["key"] == "integrations" for d in explicit.json()["analysis"]["missing_decisions"])



def test_gemini_is_not_called_by_default_even_if_server_key_is_configured(monkeypatch):
    import backend.app.main as main_module

    async def unexpected_gemini_call(*_args, **_kwargs):
        raise AssertionError("Gemini must require explicit request opt-in.")

    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-a-real-secret")
    monkeypatch.setattr(main_module, "enhance_with_gemini", unexpected_gemini_call)
    with TestClient(app) as client:
        response = client.post("/api/analyze", headers=HEADERS_A, json={"request_text": "Build a website for a local business."})
    assert response.status_code == 200
    assert response.json()["ai_status"] == "local_rules"
    assert "ai_suggestions" not in response.json()["analysis"]



def test_brief_update_rejects_excessive_or_oversized_list_items():
    with TestClient(app) as client:
        created = client.post("/api/analyze", headers=HEADERS_A, json={"request_text": "Build a website for a local business."})
        sid = created.json()["session_id"]
        payload = {
            "title": "A valid title",
            "overview": "A valid overview",
            "objectives": ["x" * 1201],
            "confirmed_requirements": [],
            "constraints": [],
            "responsibilities": [],
            "acceptance_criteria": [],
        }
        too_long_item = client.put(f"/api/sessions/{sid}/brief", headers=HEADERS_A, json=payload)
        assert too_long_item.status_code == 422
        payload["objectives"] = [f"Objective {i}" for i in range(81)]
        too_many_items = client.put(f"/api/sessions/{sid}/brief", headers=HEADERS_A, json=payload)
        assert too_many_items.status_code == 422


@pytest.mark.parametrize("request_text", [
    "Build a modern website for my fitness studio quickly. It should help customers learn about classes and contact us.",
    "Create a mobile app for college students to book campus facilities. It should be simple and secure, and launch in 6 weeks.",
    "Develop an online store for handmade products with product listings, shopping cart, online payments, order tracking and an admin dashboard. The client will provide product images. Deliver within 8 weeks.",
])
def test_round2_sample_scenarios_preserve_source_evidence_and_export_cleanly(request_text):
    with TestClient(app) as client:
        created = client.post("/api/analyze", headers=HEADERS_A, json={"request_text": request_text})
        assert created.status_code == 200
        analysis = created.json()["analysis"]
        sid = created.json()["session_id"]
        decision_ids = {decision["id"] for decision in analysis["missing_decisions"]}
        assert analysis["original_request"] == request_text
        assert all(question["decision_id"] in decision_ids for question in analysis["questions"])
        assert all(
            item["source_quote"].casefold() in request_text.casefold()
            for item in analysis["items"]
            if item.get("source_quote")
        )
        exported = client.get(f"/api/sessions/{sid}/export", headers=HEADERS_A)
        assert exported.status_code == 200
        assert request_text in exported.text
        assert "## Decision dependencies" in exported.text
        assert "## Scope change history" in exported.text


def test_complete_judge_journey_draft_confirm_revise_reopen_and_export():
    request_text = "Create a simple website for a local fitness studio."
    with TestClient(app) as client:
        created = client.post("/api/analyze", headers=HEADERS_A, json={"request_text": request_text})
        sid = created.json()["session_id"]
        analysis = created.json()["analysis"]
        pages = next(d for d in analysis["missing_decisions"] if d["key"] == "pages")
        features = next(d for d in analysis["missing_decisions"] if d["key"] == "features")
        feature_question = lambda current: next(q for q in current["questions"] if q["decision_id"] == features["id"])
        assert feature_question(analysis)["ready"] is False

        first = "Pages: Home, Classes, Trainers, Timetable and Contact."
        draft = client.post(f"/api/sessions/{sid}/answers", headers=HEADERS_A, json={
            "decision_id": pages["id"], "answer": first, "client_confirmed": False,
        })
        assert draft.status_code == 200
        assert feature_question(draft.json()["analysis"])["ready"] is False

        confirmed = client.post(f"/api/sessions/{sid}/answers", headers=HEADERS_A, json={
            "decision_id": pages["id"], "answer": first, "client_confirmed": True,
        })
        assert confirmed.status_code == 200
        assert feature_question(confirmed.json()["analysis"])["ready"] is True
        first_scope_event = confirmed.json()["analysis"]["change_log"][0]
        assert first_scope_event["client_confirmed"] is True
        assert "Clarification queue and prerequisite readiness" in first_scope_event["scope_diff"]["affected_areas"]

        revised = "Pages: Home, Classes, Trainers, Timetable, Contact and Membership."
        update = client.post(f"/api/sessions/{sid}/answers", headers=HEADERS_A, json={
            "decision_id": pages["id"], "answer": revised, "client_confirmed": True,
        })
        assert update.status_code == 200
        assert update.json()["analysis"]["change_log"][0]["previous_answer"] == first
        assert update.json()["analysis"]["change_log"][0]["new_answer"] == revised

        reopened = client.post(f"/api/sessions/{sid}/answers", headers=HEADERS_A, json={
            "decision_id": pages["id"], "answer": revised, "client_confirmed": False,
        })
        assert reopened.status_code == 200
        assert feature_question(reopened.json()["analysis"])["ready"] is False

        exported = client.get(f"/api/sessions/{sid}/export", headers=HEADERS_A)
        assert exported.status_code == 200
        assert "## Scope change history" in exported.text
        assert first in exported.text and revised in exported.text
        assert "Draft; confirmation pending" in exported.text
        assert "## Decision dependencies" in exported.text

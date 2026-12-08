from fastapi.testclient import TestClient
from backend.app.main import app

TOKEN_A = "a" * 36
TOKEN_B = "b" * 36
HEADERS_A = {"X-Workspace-Token": TOKEN_A}
HEADERS_B = {"X-Workspace-Token": TOKEN_B}


def test_health_endpoint():
    with TestClient(app) as client:
        response=client.get('/api/health')
        assert response.status_code==200
        assert client.get('/api/sessions').status_code==422
        assert response.json()['status']=='ok'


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
        assert 'Draft: client to define acceptance.' not in exported.text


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

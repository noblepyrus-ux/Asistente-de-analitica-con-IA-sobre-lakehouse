from fastapi.testclient import TestClient
from app.main import app
from app.routes import ask

client = TestClient(app)

def test_docs_and_root_work_without_credentials():
    assert client.get('/').status_code == 200
    schema = client.get('/openapi.json').json()
    assert '/ask/' in schema['paths']
    assert client.get('/docs').status_code == 200

def test_health_does_not_expose_configuration(monkeypatch):
    import app.main as main
    def fail():
        raise RuntimeError('postgresql://password-must-not-escape')
    monkeypatch.setattr(main, 'readonly_connection', fail)
    response = client.get('/health')
    assert response.status_code == 503
    assert 'password-must-not-escape' not in response.text

import pytest
@pytest.mark.parametrize('question', ['', '   ', 'x' * 2001])
def test_rejects_empty_or_oversized_question(question):
    assert client.post('/ask/', json={'question': question}).status_code == 422

def test_free_question_is_forwarded_without_a_catalogue(monkeypatch):
    seen = []
    def fake(question):
        seen.append(question)
        return {'answer': 'Respuesta simulada', 'results': [], 'status': 'success'}
    monkeypatch.setattr(ask, 'ask_question', fake)
    response = client.post('/ask/', json={'question': '  cuanto vendimo por pais sin devolusiones  '})
    assert response.status_code == 200
    assert seen == ['cuanto vendimo por pais sin devolusiones']
    assert response.json()['answer'] == 'Respuesta simulada'

def test_errors_are_sanitized(monkeypatch):
    def fail(_):
        raise RuntimeError('secret-token')
    monkeypatch.setattr(ask, 'ask_question', fail)
    response = client.post('/ask/', json={'question': 'ventas'})
    assert response.status_code == 503
    assert 'secret-token' not in response.text


def test_frontend_questions_and_evaluation_endpoints():
    assert client.get('/consultar').status_code == 200
    assert 'Lakehouse IA' in client.get('/').text
    assert client.get('/api/info').status_code == 200
    q_resp = client.get('/questions')
    assert q_resp.status_code == 200
    assert len(q_resp.json()) == 20
    ev_resp = client.get('/evaluation/summary')
    assert ev_resp.status_code == 200
    assert ev_resp.json()['total_preguntas'] == 20

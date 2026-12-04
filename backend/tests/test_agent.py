"""Pruebas del flujo real LangChain con modelo y base simulados; no miden acierto LLM."""
from contextlib import contextmanager
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage
from app.config import Settings
import app.agent as agent_module

class ToolCallingFake(FakeMessagesListChatModel):
    def bind_tools(self, tools, **kwargs):
        return self

class FakeDatabase:
    def get_usable_table_names(self):
        return ['fact_sales']
    def get_table_info(self, tables):
        return 'fact_sales(total_amount numeric, is_return boolean)'

class Result:
    def mappings(self):
        return self
    def all(self):
        return [{'total': 123}]

class Connection:
    def __init__(self):
        self.queries = []
    def execute(self, sql):
        self.queries.append(str(sql))
        return Result()

def prepare(monkeypatch, messages):
    settings = Settings(_env_file=None, NEON_READONLY_URL='postgresql://fake:fake@localhost/fake',
                        GROQ_API_KEY='fake-key')
    monkeypatch.setattr(agent_module, 'get_settings', lambda: settings)
    monkeypatch.setattr(agent_module, 'get_database', lambda: FakeDatabase())
    monkeypatch.setattr(agent_module, 'buscar_contexto', lambda pregunta: None)
    model = ToolCallingFake(responses=messages)
    monkeypatch.setattr(agent_module, 'ChatGroq', lambda **kwargs: model)
    connection = Connection()
    @contextmanager
    def connect():
        yield connection
    monkeypatch.setattr(agent_module, 'readonly_connection', connect)
    monkeypatch.setattr(agent_module, 'configure_transaction', lambda conn: None)
    return connection

def call(name, args, identifier):
    return AIMessage(content='', tool_calls=[{'name': name, 'args': args, 'id': identifier}])

def test_langchain_tools_query_and_answer(monkeypatch):
    conn = prepare(monkeypatch, [
        call('listar_tablas', {}, 't1'),
        call('consultar_esquema', {'table_names': ['fact_sales']}, 't2'),
        call('ejecutar_sql', {'query': 'SELECT SUM(total_amount) AS total FROM fact_sales WHERE is_return=false'}, 't3'),
        AIMessage(content='Las ventas son 123, excluyendo devoluciones.'),
    ])
    result = agent_module.ask_question('cuanto vendimo sin devolusiones')
    assert result['results'] == [{'total': 123}]
    assert result['answer'] == 'Las ventas son 123, excluyendo devoluciones.'
    assert len(conn.queries) == 1
    assert 'LIMIT 101' in conn.queries[0]

def test_tool_does_not_execute_a_write(monkeypatch):
    conn = prepare(monkeypatch, [
        call('ejecutar_sql', {'query': 'DELETE FROM fact_sales'}, 't1'),
        AIMessage(content='No puedo modificar datos.'),
    ])
    result = agent_module.ask_question('borra las ventas')
    assert conn.queries == []
    assert result['results'] == []

def test_clarification_does_not_execute_sql(monkeypatch):
    conn = prepare(monkeypatch, [AIMessage(content='¿De qué mes quieres consultar las ventas?')])
    result = agent_module.ask_question('y ese mes cuanto fue')
    assert conn.queries == []
    assert 'mes' in result['answer']

def test_results_are_bounded_and_marked_truncated(monkeypatch):
    conn = prepare(monkeypatch, [
        call('ejecutar_sql', {'query': 'SELECT total_amount FROM fact_sales'}, 't1'),
        AIMessage(content='Se muestra una muestra limitada.'),
    ])
    class ManyRows(Result):
        def all(self):
            return [{'total_amount': n} for n in range(101)]
    conn.execute = lambda sql: ManyRows()
    result = agent_module.ask_question('muestra todas las ventas')
    assert len(result['results']) == 100
    assert result['truncated'] is True

def test_database_errors_do_not_reach_model_or_api(monkeypatch):
    from sqlalchemy.exc import SQLAlchemyError
    conn = prepare(monkeypatch, [
        call('ejecutar_sql', {'query': 'SELECT total_amount FROM fact_sales'}, 't1'),
        AIMessage(content='No pude obtener los datos.'),
    ])
    def fail(sql):
        raise SQLAlchemyError('private-db-password')
    conn.execute = fail
    result = agent_module.ask_question('ventas totales')
    assert result['status'] == 'error'
    assert 'private-db-password' not in str(result)
    assert result['results'] == []

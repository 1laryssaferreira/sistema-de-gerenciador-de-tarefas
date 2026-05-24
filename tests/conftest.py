# tests/conftest.py
# Fixtures compartilhadas entre todos os arquivos de teste
# O conftest.py é carregado automaticamente pelo Pytest

import pytest
from src.app import create_app
from src.database import db as _db


# ── Configuração do app de teste ──────────────────────────────────────

@pytest.fixture(scope="session")
def app():
    """
    Cria uma instância da aplicação configurada para testes.
    Usa banco SQLite em memória — limpo a cada sessão de teste.
    """
    test_app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "SECRET_KEY": "test-secret-key",
    })

    with test_app.app_context():
        _db.create_all()
        yield test_app
        _db.drop_all()


@pytest.fixture(scope="function")
def client(app):
    """Cliente HTTP do Flask para fazer requisições nos testes."""
    return app.test_client()


@pytest.fixture(scope="function", autouse=True)
def clean_db(app):
    """
    Limpa todas as tabelas antes de cada teste individualmente.
    Garante isolamento entre os testes.
    """
    with app.app_context():
        yield
        _db.session.rollback()
        for table in reversed(_db.metadata.sorted_tables):
            _db.session.execute(table.delete())
        _db.session.commit()


# ── Fixtures de dados reutilizáveis ───────────────────────────────────

@pytest.fixture
def user_data():
    """Dados válidos para criar um usuário padrão."""
    return {
        "name":     "João Silva",
        "email":    "joao@techflow.com",
        "password": "senha123",
        "profile":  "user",
    }


@pytest.fixture
def manager_data():
    """Dados válidos para criar um usuário gerente."""
    return {
        "name":     "Ana Gestora",
        "email":    "ana@techflow.com",
        "password": "gerente456",
        "profile":  "manager",
    }


@pytest.fixture
def registered_user(client, user_data):
    """Registra um usuário e retorna os dados + token JWT."""
    # Registra
    client.post("/api/auth/register", json=user_data)
    # Faz login para obter o token
    resp  = client.post("/api/auth/login", json={
        "email":    user_data["email"],
        "password": user_data["password"],
    })
    token = resp.get_json()["token"]
    return {"user_data": user_data, "token": token}


@pytest.fixture
def auth_headers(registered_user):
    """Header de Authorization pronto para ser usado nas requisições autenticadas."""
    return {"Authorization": f"Bearer {registered_user['token']}"}


@pytest.fixture
def task_data():
    """Dados válidos para criar uma tarefa."""
    return {
        "title":       "Implementar tela de login",
        "description": "Criar formulário com validação de e-mail e senha",
        "priority":    2,
    }

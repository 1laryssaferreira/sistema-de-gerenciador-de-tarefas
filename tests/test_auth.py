# tests/test_auth.py
# Testes unitários do módulo de autenticação
# Cobre: registro, login, validação de entradas, proteção de rotas

import pytest


class TestRegister:
    """Testes para o endpoint POST /api/auth/register"""

    def test_register_success(self, client, user_data):
        """T01 — Registro com dados válidos deve retornar 201."""
        resp = client.post("/api/auth/register", json=user_data)
        assert resp.status_code == 201
        body = resp.get_json()
        assert body["user"]["email"] == user_data["email"]
        assert body["user"]["name"]  == user_data["name"]
        assert "password" not in body["user"]   # senha nunca exposta

    def test_register_missing_name(self, client, user_data):
        """T02 — Registro sem nome deve retornar 400."""
        user_data.pop("name")
        resp = client.post("/api/auth/register", json=user_data)
        assert resp.status_code == 400
        assert "name" in resp.get_json()["error"].lower()

    def test_register_invalid_email(self, client, user_data):
        """T03 — Registro com e-mail inválido deve retornar 400."""
        user_data["email"] = "email-sem-arroba"
        resp = client.post("/api/auth/register", json=user_data)
        assert resp.status_code == 400

    def test_register_short_password(self, client, user_data):
        """T04 — Senha com menos de 6 caracteres deve retornar 400."""
        user_data["password"] = "abc"
        resp = client.post("/api/auth/register", json=user_data)
        assert resp.status_code == 400

    def test_register_duplicate_email(self, client, user_data):
        """T05 — Registro com e-mail já cadastrado deve retornar 400."""
        client.post("/api/auth/register", json=user_data)
        resp = client.post("/api/auth/register", json=user_data)
        assert resp.status_code == 400
        assert "cadastrado" in resp.get_json()["error"].lower()

    def test_register_invalid_profile(self, client, user_data):
        """T06 — Perfil inválido deve retornar 400."""
        user_data["profile"] = "admin"
        resp = client.post("/api/auth/register", json=user_data)
        assert resp.status_code == 400


class TestLogin:
    """Testes para o endpoint POST /api/auth/login"""

    def test_login_success(self, client, user_data):
        """T07 — Login com credenciais válidas deve retornar 200 + token JWT."""
        client.post("/api/auth/register", json=user_data)
        resp = client.post("/api/auth/login", json={
            "email":    user_data["email"],
            "password": user_data["password"],
        })
        assert resp.status_code == 200
        body = resp.get_json()
        assert "token"       in body
        assert body["token"] != ""
        assert body["user"]["email"] == user_data["email"]

    def test_login_wrong_password(self, client, user_data):
        """T08 — Login com senha incorreta deve retornar 401."""
        client.post("/api/auth/register", json=user_data)
        resp = client.post("/api/auth/login", json={
            "email":    user_data["email"],
            "password": "senha-errada",
        })
        assert resp.status_code == 401

    def test_login_nonexistent_email(self, client):
        """T09 — Login com e-mail não cadastrado deve retornar 401."""
        resp = client.post("/api/auth/login", json={
            "email":    "naoexiste@test.com",
            "password": "qualquer",
        })
        assert resp.status_code == 401

    def test_login_missing_fields(self, client):
        """T10 — Login sem campos deve retornar 400."""
        resp = client.post("/api/auth/login", json={})
        assert resp.status_code == 400


class TestProtectedRoute:
    """Testes de proteção de rotas com JWT"""

    def test_access_protected_without_token(self, client):
        """T11 — Acessar rota protegida sem token deve retornar 401."""
        resp = client.get("/api/tasks")
        assert resp.status_code == 401

    def test_access_protected_with_invalid_token(self, client):
        """T12 — Token inválido deve retornar 401."""
        resp = client.get("/api/tasks", headers={"Authorization": "Bearer token-invalido"})
        assert resp.status_code == 401

    def test_access_protected_with_valid_token(self, client, auth_headers):
        """T13 — Token válido deve permitir acesso à rota protegida."""
        resp = client.get("/api/tasks", headers=auth_headers)
        assert resp.status_code == 200

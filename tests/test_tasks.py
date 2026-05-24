# tests/test_tasks.py
# Testes unitários do módulo de tarefas
# Cobre: CRUD completo + alteração de status (Kanban)

import pytest


class TestCreateTask:
    """Testes para POST /api/tasks"""

    def test_create_task_success(self, client, auth_headers, task_data):
        """T01 — Criar tarefa com dados válidos deve retornar 201."""
        resp = client.post("/api/tasks", json=task_data, headers=auth_headers)
        assert resp.status_code == 201
        body = resp.get_json()
        assert body["task"]["title"]    == task_data["title"]
        assert body["task"]["status"]   == "todo"      # status padrão
        assert body["task"]["priority"] == 2

    def test_create_task_missing_title(self, client, auth_headers):
        """T02 — Criar tarefa sem título deve retornar 400."""
        resp = client.post("/api/tasks", json={"description": "sem título"}, headers=auth_headers)
        assert resp.status_code == 400
        assert "title" in resp.get_json()["error"].lower()

    def test_create_task_empty_title(self, client, auth_headers):
        """T03 — Título vazio (espaços) deve retornar 400."""
        resp = client.post("/api/tasks", json={"title": "   "}, headers=auth_headers)
        assert resp.status_code == 400

    def test_create_task_invalid_priority(self, client, auth_headers):
        """T04 — Prioridade fora do intervalo (1-3) deve retornar 400."""
        resp = client.post("/api/tasks", json={"title": "Teste", "priority": 5}, headers=auth_headers)
        assert resp.status_code == 400

    def test_create_task_with_deadline(self, client, auth_headers, task_data):
        """T05 — Criar tarefa com prazo válido deve persistir o deadline."""
        task_data["deadline"] = "2030-12-31T18:00:00"
        resp = client.post("/api/tasks", json=task_data, headers=auth_headers)
        assert resp.status_code == 201
        assert resp.get_json()["task"]["deadline"] is not None

    def test_create_task_invalid_deadline(self, client, auth_headers, task_data):
        """T06 — Prazo com formato inválido deve retornar 400."""
        task_data["deadline"] = "31/12/2030"
        resp = client.post("/api/tasks", json=task_data, headers=auth_headers)
        assert resp.status_code == 400

    def test_create_high_priority_generates_notification(self, client, auth_headers):
        """T07 — Tarefa de alta prioridade deve gerar notificação automática."""
        resp = client.post("/api/tasks", json={"title": "Urgente!", "priority": 3}, headers=auth_headers)
        assert resp.status_code == 201
        # Verifica se a notificação foi criada
        notif_resp = client.get("/api/notifications", headers=auth_headers)
        notifs = notif_resp.get_json()["notifications"]
        high_prio_notifs = [n for n in notifs if n["type"] == "high_priority_created"]
        assert len(high_prio_notifs) == 1


class TestReadTask:
    """Testes para GET /api/tasks e GET /api/tasks/<id>"""

    def test_list_tasks_empty(self, client, auth_headers):
        """T08 — Lista de tarefas vazia deve retornar 200 com lista vazia."""
        resp = client.get("/api/tasks", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.get_json()["tasks"] == []

    def test_list_tasks_returns_user_tasks(self, client, auth_headers, task_data):
        """T09 — Listar tarefas deve retornar apenas tarefas do usuário logado."""
        client.post("/api/tasks", json=task_data, headers=auth_headers)
        resp = client.get("/api/tasks", headers=auth_headers)
        assert resp.status_code == 200
        assert len(resp.get_json()["tasks"]) == 1

    def test_get_task_by_id(self, client, auth_headers, task_data):
        """T10 — Buscar tarefa por ID válido deve retornar 200."""
        create_resp = client.post("/api/tasks", json=task_data, headers=auth_headers)
        task_id     = create_resp.get_json()["task"]["id"]
        resp        = client.get(f"/api/tasks/{task_id}", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.get_json()["task"]["id"] == task_id

    def test_get_nonexistent_task(self, client, auth_headers):
        """T11 — Buscar tarefa inexistente deve retornar 404."""
        resp = client.get("/api/tasks/9999", headers=auth_headers)
        assert resp.status_code == 404

    def test_filter_tasks_by_status(self, client, auth_headers, task_data):
        """T12 — Filtrar tarefas por status deve retornar apenas as corretas."""
        client.post("/api/tasks", json=task_data, headers=auth_headers)
        resp = client.get("/api/tasks?status=todo", headers=auth_headers)
        assert resp.status_code == 200
        tasks = resp.get_json()["tasks"]
        assert all(t["status"] == "todo" for t in tasks)

    def test_filter_tasks_invalid_status(self, client, auth_headers):
        """T13 — Status inválido no filtro deve retornar 400."""
        resp = client.get("/api/tasks?status=invalido", headers=auth_headers)
        assert resp.status_code == 400


class TestUpdateTask:
    """Testes para PUT /api/tasks/<id>"""

    def _create_task(self, client, auth_headers, task_data):
        """Helper: cria uma tarefa e retorna o ID."""
        resp = client.post("/api/tasks", json=task_data, headers=auth_headers)
        return resp.get_json()["task"]["id"]

    def test_update_task_title(self, client, auth_headers, task_data):
        """T14 — Atualizar título deve persistir a mudança."""
        task_id = self._create_task(client, auth_headers, task_data)
        resp    = client.put(f"/api/tasks/{task_id}", json={"title": "Novo título"}, headers=auth_headers)
        assert resp.status_code == 200
        assert resp.get_json()["task"]["title"] == "Novo título"

    def test_update_task_empty_title(self, client, auth_headers, task_data):
        """T15 — Atualizar para título vazio deve retornar 400."""
        task_id = self._create_task(client, auth_headers, task_data)
        resp    = client.put(f"/api/tasks/{task_id}", json={"title": ""}, headers=auth_headers)
        assert resp.status_code == 400

    def test_update_nonexistent_task(self, client, auth_headers):
        """T16 — Atualizar tarefa inexistente deve retornar 404."""
        resp = client.put("/api/tasks/9999", json={"title": "x"}, headers=auth_headers)
        assert resp.status_code == 404


class TestDeleteTask:
    """Testes para DELETE /api/tasks/<id>"""

    def test_delete_task_success(self, client, auth_headers, task_data):
        """T17 — Excluir tarefa existente deve retornar 200."""
        create_resp = client.post("/api/tasks", json=task_data, headers=auth_headers)
        task_id     = create_resp.get_json()["task"]["id"]
        resp        = client.delete(f"/api/tasks/{task_id}", headers=auth_headers)
        assert resp.status_code == 200

    def test_delete_task_actually_removes(self, client, auth_headers, task_data):
        """T18 — Tarefa excluída não deve aparecer na listagem."""
        create_resp = client.post("/api/tasks", json=task_data, headers=auth_headers)
        task_id     = create_resp.get_json()["task"]["id"]
        client.delete(f"/api/tasks/{task_id}", headers=auth_headers)
        resp = client.get(f"/api/tasks/{task_id}", headers=auth_headers)
        assert resp.status_code == 404

    def test_delete_nonexistent_task(self, client, auth_headers):
        """T19 — Excluir tarefa inexistente deve retornar 404."""
        resp = client.delete("/api/tasks/9999", headers=auth_headers)
        assert resp.status_code == 404


class TestKanbanStatus:
    """Testes para PATCH /api/tasks/<id>/status"""

    def _create_task(self, client, auth_headers, task_data):
        resp = client.post("/api/tasks", json=task_data, headers=auth_headers)
        return resp.get_json()["task"]["id"]

    def test_update_status_to_in_progress(self, client, auth_headers, task_data):
        """T20 — Mover tarefa para 'in_progress' deve atualizar status."""
        task_id = self._create_task(client, auth_headers, task_data)
        resp    = client.patch(f"/api/tasks/{task_id}/status", json={"status": "in_progress"}, headers=auth_headers)
        assert resp.status_code == 200
        assert resp.get_json()["task"]["status"] == "in_progress"

    def test_update_status_to_done(self, client, auth_headers, task_data):
        """T21 — Mover tarefa para 'done' deve atualizar status."""
        task_id = self._create_task(client, auth_headers, task_data)
        resp    = client.patch(f"/api/tasks/{task_id}/status", json={"status": "done"}, headers=auth_headers)
        assert resp.status_code == 200
        assert resp.get_json()["task"]["status"] == "done"

    def test_update_status_invalid(self, client, auth_headers, task_data):
        """T22 — Status inválido deve retornar 400."""
        task_id = self._create_task(client, auth_headers, task_data)
        resp    = client.patch(f"/api/tasks/{task_id}/status", json={"status": "invalid"}, headers=auth_headers)
        assert resp.status_code == 400

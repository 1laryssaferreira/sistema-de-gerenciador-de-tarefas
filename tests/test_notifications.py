# tests/test_notifications.py
# Testes unitários do módulo de notificações (mudança de escopo — Sprint 3)

import pytest
from datetime import datetime, timedelta, timezone


class TestListNotifications:
    """Testes para GET /api/notifications"""

    def test_list_empty_notifications(self, client, auth_headers):
        """T01 — Sem notificações, deve retornar lista vazia."""
        resp = client.get("/api/notifications", headers=auth_headers)
        assert resp.status_code == 200
        body = resp.get_json()
        assert body["notifications"] == []
        assert body["unread_count"]  == 0

    def test_high_priority_task_generates_notification(self, client, auth_headers):
        """T02 — Criar tarefa de alta prioridade deve gerar notificação."""
        client.post("/api/tasks", json={"title": "Tarefa crítica", "priority": 3}, headers=auth_headers)
        resp  = client.get("/api/notifications", headers=auth_headers)
        notifs = resp.get_json()["notifications"]
        assert any(n["type"] == "high_priority_created" for n in notifs)

    def test_unread_count_is_correct(self, client, auth_headers):
        """T03 — O contador de não lidas deve refletir o número correto."""
        # Cria 2 tarefas de alta prioridade → 2 notificações não lidas
        client.post("/api/tasks", json={"title": "Alta 1", "priority": 3}, headers=auth_headers)
        client.post("/api/tasks", json={"title": "Alta 2", "priority": 3}, headers=auth_headers)
        resp = client.get("/api/notifications", headers=auth_headers)
        assert resp.get_json()["unread_count"] == 2

    def test_normal_priority_task_no_notification(self, client, auth_headers):
        """T04 — Tarefas de prioridade normal (1 ou 2) não geram notificação."""
        client.post("/api/tasks", json={"title": "Normal", "priority": 2}, headers=auth_headers)
        resp   = client.get("/api/notifications", headers=auth_headers)
        notifs = resp.get_json()["notifications"]
        # Pode haver notificações de deadline, mas não de high_priority_created
        high_prio = [n for n in notifs if n["type"] == "high_priority_created"]
        assert len(high_prio) == 0


class TestMarkAsRead:
    """Testes para PATCH /api/notifications/<id>/read"""

    def _get_first_notification_id(self, client, auth_headers):
        """Helper: cria uma notificação e retorna seu ID."""
        client.post("/api/tasks", json={"title": "Alta", "priority": 3}, headers=auth_headers)
        resp   = client.get("/api/notifications", headers=auth_headers)
        notifs = resp.get_json()["notifications"]
        return notifs[0]["id"]

    def test_mark_notification_as_read(self, client, auth_headers):
        """T05 — Marcar notificação como lida deve alterar is_read para True."""
        notif_id = self._get_first_notification_id(client, auth_headers)
        resp     = client.patch(f"/api/notifications/{notif_id}/read", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.get_json()["notification"]["is_read"] is True

    def test_mark_nonexistent_notification(self, client, auth_headers):
        """T06 — Marcar notificação inexistente como lida deve retornar 404."""
        resp = client.patch("/api/notifications/9999/read", headers=auth_headers)
        assert resp.status_code == 404

    def test_unread_count_decreases_after_read(self, client, auth_headers):
        """T07 — Marcar como lida deve decrementar o contador de não lidas."""
        notif_id = self._get_first_notification_id(client, auth_headers)
        # Antes: 1 não lida
        before = client.get("/api/notifications", headers=auth_headers).get_json()["unread_count"]
        assert before == 1
        # Marca como lida
        client.patch(f"/api/notifications/{notif_id}/read", headers=auth_headers)
        # Depois: 0 não lidas
        after = client.get("/api/notifications", headers=auth_headers).get_json()["unread_count"]
        assert after == 0


class TestMarkAllAsRead:
    """Testes para PATCH /api/notifications/read-all"""

    def test_mark_all_as_read(self, client, auth_headers):
        """T08 — Marcar todas como lidas deve zerar o contador de não lidas."""
        # Cria 3 tarefas de alta prioridade → 3 notificações
        for i in range(3):
            client.post("/api/tasks", json={"title": f"Alta {i}", "priority": 3}, headers=auth_headers)

        resp = client.patch("/api/notifications/read-all", headers=auth_headers)
        assert resp.status_code == 200

        after = client.get("/api/notifications", headers=auth_headers).get_json()["unread_count"]
        assert after == 0

    def test_mark_all_read_no_notifications(self, client, auth_headers):
        """T09 — Marcar todas como lidas sem notificações deve retornar 200."""
        resp = client.patch("/api/notifications/read-all", headers=auth_headers)
        assert resp.status_code == 200


class TestDeadlineWarning:
    """Testes para notificações automáticas de prazo"""

    def test_deadline_warning_created_for_near_deadline(self, client, auth_headers, app):
        """T10 — Tarefa com prazo em menos de 24h deve gerar notificação de alerta."""
        from src.database import db
        from src.models.task import Task

        # Cria tarefa com prazo em 2 horas (dentro das próximas 24h)
        near_deadline = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
        resp = client.post("/api/tasks", json={
            "title":    "Tarefa com prazo próximo",
            "priority": 2,
            "deadline": near_deadline,
        }, headers=auth_headers)
        assert resp.status_code == 201

        # Acessa notificações — deve disparar a verificação de prazo
        notif_resp = client.get("/api/notifications", headers=auth_headers)
        notifs     = notif_resp.get_json()["notifications"]
        deadline_warnings = [n for n in notifs if n["type"] == "deadline_warning"]
        assert len(deadline_warnings) >= 1

    def test_no_duplicate_deadline_warning(self, client, auth_headers):
        """T11 — Consultar notificações várias vezes não deve duplicar alertas."""
        near_deadline = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
        client.post("/api/tasks", json={
            "title":    "Prazo iminente",
            "priority": 1,
            "deadline": near_deadline,
        }, headers=auth_headers)

        # Acessa notificações 3 vezes seguidas
        client.get("/api/notifications", headers=auth_headers)
        client.get("/api/notifications", headers=auth_headers)
        resp   = client.get("/api/notifications", headers=auth_headers)
        notifs = resp.get_json()["notifications"]

        deadline_warnings = [n for n in notifs if n["type"] == "deadline_warning"]
        assert len(deadline_warnings) == 1   # sem duplicatas

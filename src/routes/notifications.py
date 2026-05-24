# src/routes/notifications.py
# Rotas do módulo de notificações — adicionado na mudança de escopo (Sprint 3)

from datetime import datetime, timedelta, timezone
from flask import Blueprint, jsonify, g
from src.database import db
from src.models.notification import Notification
from src.models.task import Task
from src.utils.auth_helper import login_required

notifications_bp = Blueprint("notifications", __name__, url_prefix="/api/notifications")


# ──────────────────────────────────────────────────────────────
# GET /api/notifications  — lista notificações do usuário
# ──────────────────────────────────────────────────────────────
@notifications_bp.route("", methods=["GET"])
@login_required
def list_notifications():
    """
    Lista todas as notificações do usuário autenticado,
    ordenadas da mais recente para a mais antiga.
    Também verifica e gera notificações de prazo automaticamente.
    """
    # Verifica tarefas com prazo próximo e gera notificações se necessário
    _check_and_create_deadline_warnings(g.user_id)

    notifications = (
        Notification.query
        .filter_by(user_id=g.user_id)
        .order_by(Notification.created_at.desc())
        .all()
    )
    return jsonify({
        "notifications":   [n.to_dict() for n in notifications],
        "unread_count":    sum(1 for n in notifications if not n.is_read),
    }), 200


# ──────────────────────────────────────────────────────────────
# PATCH /api/notifications/<id>/read  — marca como lida
# ──────────────────────────────────────────────────────────────
@notifications_bp.route("/<int:notif_id>/read", methods=["PATCH"])
@login_required
def mark_as_read(notif_id: int):
    """Marca uma notificação específica como lida."""
    notif = Notification.query.filter_by(id=notif_id, user_id=g.user_id).first()
    if not notif:
        return jsonify({"error": "Notificação não encontrada"}), 404

    notif.is_read = True
    db.session.commit()
    return jsonify({"message": "Notificação marcada como lida", "notification": notif.to_dict()}), 200


# ──────────────────────────────────────────────────────────────
# PATCH /api/notifications/read-all  — marca todas como lidas
# ──────────────────────────────────────────────────────────────
@notifications_bp.route("/read-all", methods=["PATCH"])
@login_required
def mark_all_as_read():
    """Marca todas as notificações do usuário como lidas."""
    Notification.query.filter_by(user_id=g.user_id, is_read=False).update({"is_read": True})
    db.session.commit()
    return jsonify({"message": "Todas as notificações foram marcadas como lidas"}), 200


# ──────────────────────────────────────────────────────────────
# Função auxiliar privada
# ──────────────────────────────────────────────────────────────

def _check_and_create_deadline_warnings(user_id: int) -> None:
    """
    Verifica tarefas com prazo em menos de 24 horas e cria notificações
    de alerta caso ainda não existam para aquela tarefa.

    Esta função é chamada automaticamente ao listar notificações.
    """
    now      = datetime.now(timezone.utc)
    deadline = now + timedelta(hours=24)

    # Tarefas do usuário com prazo próximo e não concluídas
    tasks_near_deadline = (
        Task.query
        .filter(
            Task.user_id == user_id,
            Task.status  != "done",
            Task.deadline.isnot(None),
            Task.deadline <= deadline,
            Task.deadline >= now,
        )
        .all()
    )

    for task in tasks_near_deadline:
        # Evita duplicar notificação para a mesma tarefa
        already_notified = Notification.query.filter_by(
            task_id=task.id,
            type="deadline_warning",
        ).first()

        if not already_notified:
            notif = Notification.deadline_warning(task, user_id)
            db.session.add(notif)

    if tasks_near_deadline:
        db.session.commit()

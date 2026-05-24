# src/routes/tasks.py
# CRUD completo de tarefas + alteração de status (Kanban)

from datetime import datetime, timezone
from flask import Blueprint, request, jsonify, g
from src.database import db
from src.models.task import Task, VALID_STATUSES
from src.models.notification import Notification
from src.utils.auth_helper import login_required

tasks_bp = Blueprint("tasks", __name__, url_prefix="/api/tasks")


# ──────────────────────────────────────────────────────────────
# GET /api/tasks  — lista todas as tarefas do usuário logado
# ──────────────────────────────────────────────────────────────
@tasks_bp.route("", methods=["GET"])
@login_required
def list_tasks():
    """
    Lista tarefas do usuário autenticado.
    Query params opcionais:
        status   — filtra por status ('todo', 'in_progress', 'done')
        priority — filtra por prioridade (1, 2 ou 3)
    """
    query = Task.query.filter_by(user_id=g.user_id)

    status_filter = request.args.get("status")
    if status_filter:
        if status_filter not in VALID_STATUSES:
            return jsonify({"error": f"Status inválido. Use: {VALID_STATUSES}"}), 400
        query = query.filter_by(status=status_filter)

    priority_filter = request.args.get("priority")
    if priority_filter:
        try:
            query = query.filter_by(priority=int(priority_filter))
        except ValueError:
            return jsonify({"error": "Prioridade deve ser 1, 2 ou 3"}), 400

    tasks = query.order_by(Task.priority.desc(), Task.created_at.asc()).all()
    return jsonify({"tasks": [t.to_dict() for t in tasks]}), 200


# ──────────────────────────────────────────────────────────────
# POST /api/tasks  — cria uma nova tarefa
# ──────────────────────────────────────────────────────────────
@tasks_bp.route("", methods=["POST"])
@login_required
def create_task():
    """
    Cria uma nova tarefa para o usuário autenticado.

    Body JSON:
        title       (str, obrigatório)
        description (str, opcional)
        priority    (int, opcional: 1=baixa, 2=média, 3=alta — padrão 2)
        deadline    (str ISO 8601, opcional — ex: '2025-12-31T18:00:00')
    """
    data = request.get_json(silent=True) or {}

    title = data.get("title", "").strip()
    if not title:
        return jsonify({"error": "O campo 'title' é obrigatório"}), 400

    priority = data.get("priority", 2)
    if not Task.validate_priority(priority):
        return jsonify({"error": "Prioridade inválida. Use 1 (baixa), 2 (média) ou 3 (alta)"}), 400

    # Converte deadline de string ISO para datetime, se fornecida
    deadline = None
    deadline_str = data.get("deadline")
    if deadline_str:
        try:
            deadline = datetime.fromisoformat(deadline_str)
        except ValueError:
            return jsonify({"error": "Formato de prazo inválido. Use ISO 8601 (ex: 2025-12-31T18:00:00)"}), 400

    task = Task(
        title=title,
        description=data.get("description", ""),
        priority=priority,
        deadline=deadline,
        user_id=g.user_id,
    )
    db.session.add(task)
    db.session.flush()  # garante task.id antes de criar notificação

    # Notificação automática para tarefas de alta prioridade (mudança de escopo)
    if priority == 3:
        notif = Notification.high_priority_created(task, g.user_id)
        db.session.add(notif)

    db.session.commit()
    return jsonify({"message": "Tarefa criada com sucesso", "task": task.to_dict()}), 201


# ──────────────────────────────────────────────────────────────
# GET /api/tasks/<id>  — busca uma tarefa por ID
# ──────────────────────────────────────────────────────────────
@tasks_bp.route("/<int:task_id>", methods=["GET"])
@login_required
def get_task(task_id: int):
    """Retorna os dados de uma tarefa específica do usuário autenticado."""
    task = Task.query.filter_by(id=task_id, user_id=g.user_id).first()
    if not task:
        return jsonify({"error": "Tarefa não encontrada"}), 404
    return jsonify({"task": task.to_dict()}), 200


# ──────────────────────────────────────────────────────────────
# PUT /api/tasks/<id>  — atualiza título, descrição, prioridade, prazo
# ──────────────────────────────────────────────────────────────
@tasks_bp.route("/<int:task_id>", methods=["PUT"])
@login_required
def update_task(task_id: int):
    """
    Atualiza os campos de uma tarefa (exceto status — use PATCH /status).

    Body JSON (todos opcionais):
        title, description, priority, deadline
    """
    task = Task.query.filter_by(id=task_id, user_id=g.user_id).first()
    if not task:
        return jsonify({"error": "Tarefa não encontrada"}), 404

    data = request.get_json(silent=True) or {}

    if "title" in data:
        title = data["title"].strip()
        if not title:
            return jsonify({"error": "O título não pode ser vazio"}), 400
        task.title = title

    if "description" in data:
        task.description = data["description"]

    if "priority" in data:
        if not Task.validate_priority(data["priority"]):
            return jsonify({"error": "Prioridade inválida"}), 400
        task.priority = data["priority"]

    if "deadline" in data:
        if data["deadline"] is None:
            task.deadline = None
        else:
            try:
                task.deadline = datetime.fromisoformat(data["deadline"])
            except ValueError:
                return jsonify({"error": "Formato de prazo inválido"}), 400

    task.updated_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({"message": "Tarefa atualizada", "task": task.to_dict()}), 200


# ──────────────────────────────────────────────────────────────
# DELETE /api/tasks/<id>  — exclui uma tarefa
# ──────────────────────────────────────────────────────────────
@tasks_bp.route("/<int:task_id>", methods=["DELETE"])
@login_required
def delete_task(task_id: int):
    """Remove permanentemente uma tarefa do usuário autenticado."""
    task = Task.query.filter_by(id=task_id, user_id=g.user_id).first()
    if not task:
        return jsonify({"error": "Tarefa não encontrada"}), 404

    db.session.delete(task)
    db.session.commit()
    return jsonify({"message": "Tarefa excluída com sucesso"}), 200


# ──────────────────────────────────────────────────────────────
# PATCH /api/tasks/<id>/status  — move tarefa no Kanban
# ──────────────────────────────────────────────────────────────
@tasks_bp.route("/<int:task_id>/status", methods=["PATCH"])
@login_required
def update_status(task_id: int):
    """
    Altera o status de uma tarefa (movimenta no quadro Kanban).

    Body JSON:
        status (str, obrigatório: 'todo' | 'in_progress' | 'done')
    """
    task = Task.query.filter_by(id=task_id, user_id=g.user_id).first()
    if not task:
        return jsonify({"error": "Tarefa não encontrada"}), 404

    data   = request.get_json(silent=True) or {}
    status = data.get("status", "")

    if not Task.validate_status(status):
        return jsonify({"error": f"Status inválido. Use: {VALID_STATUSES}"}), 400

    task.status     = status
    task.updated_at = datetime.now(timezone.utc)
    db.session.commit()

    return jsonify({"message": f"Status atualizado para '{status}'", "task": task.to_dict()}), 200

# src/models/notification.py
# Modelo de Notificação — adicionado na mudança de escopo (Sprint 3)
# Alerta usuários quando uma tarefa está próxima ao prazo (< 24h)
# ou quando uma tarefa de alta prioridade é criada.

from datetime import datetime, timezone
from src.database import db

# Tipos de notificação suportados
NOTIFICATION_TYPES = ("deadline_warning", "high_priority_created", "task_overdue")


class Notification(db.Model):
    """
    Modelo de Notificação.
    Gerada automaticamente pelo sistema em dois casos:
      1. Tarefa com prazo em menos de 24 horas ('deadline_warning')
      2. Tarefa de alta prioridade (priority=3) recém-criada ('high_priority_created')
      3. Tarefa com prazo já vencido ('task_overdue')
    """
    __tablename__ = "notifications"

    id         = db.Column(db.Integer, primary_key=True)
    message    = db.Column(db.String(300), nullable=False)
    type       = db.Column(db.String(30), nullable=False)   # ver NOTIFICATION_TYPES
    is_read    = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Chaves estrangeiras
    task_id = db.Column(db.Integer, db.ForeignKey("tasks.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    # Relacionamentos
    task = db.relationship("Task", back_populates="notifications")
    user = db.relationship("User", back_populates="notifications")

    # ------------------------------------------------------------------
    # Factory methods
    # ------------------------------------------------------------------

    @classmethod
    def deadline_warning(cls, task, user_id: int) -> "Notification":
        """Cria uma notificação de alerta de prazo próximo."""
        return cls(
            message=f"Atenção: a tarefa '{task.title}' vence em menos de 24 horas!",
            type="deadline_warning",
            task_id=task.id,
            user_id=user_id,
        )

    @classmethod
    def high_priority_created(cls, task, user_id: int) -> "Notification":
        """Cria uma notificação para tarefas de alta prioridade recém-criadas."""
        return cls(
            message=f"Nova tarefa de ALTA prioridade criada: '{task.title}'",
            type="high_priority_created",
            task_id=task.id,
            user_id=user_id,
        )

    # ------------------------------------------------------------------
    # Serialização
    # ------------------------------------------------------------------

    def to_dict(self) -> dict:
        return {
            "id":         self.id,
            "message":    self.message,
            "type":       self.type,
            "is_read":    self.is_read,
            "task_id":    self.task_id,
            "user_id":    self.user_id,
            "created_at": self.created_at.isoformat(),
        }

    def __repr__(self) -> str:
        return f"<Notification {self.type} task={self.task_id}>"

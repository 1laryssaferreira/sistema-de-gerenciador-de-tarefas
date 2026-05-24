# src/models/task.py
# Modelo de Tarefa — entidade central do sistema TaskFlow

from datetime import datetime, timezone
from src.database import db

# Valores válidos para o campo 'status' (fluxo Kanban)
VALID_STATUSES = ("todo", "in_progress", "done")

# Valores válidos para prioridade
VALID_PRIORITIES = (1, 2, 3)  # 1=baixa, 2=média, 3=alta


class Task(db.Model):
    """
    Modelo de Tarefa.
    O campo 'status' controla a posição no quadro Kanban:
      - 'todo'        → A Fazer
      - 'in_progress' → Em Progresso
      - 'done'        → Concluído
    """
    __tablename__ = "tasks"

    id          = db.Column(db.Integer, primary_key=True)
    title       = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default="")
    status      = db.Column(db.String(20), default="todo", nullable=False)
    priority    = db.Column(db.Integer, default=2, nullable=False)   # 1=baixa 2=média 3=alta
    deadline    = db.Column(db.DateTime, nullable=True)
    created_at  = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at  = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                            onupdate=lambda: datetime.now(timezone.utc))

    # Chave estrangeira → usuário dono da tarefa
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    # Relacionamentos
    user          = db.relationship("User", back_populates="tasks")
    notifications = db.relationship("Notification", back_populates="task", cascade="all, delete-orphan")

    # ------------------------------------------------------------------
    # Validações de negócio
    # ------------------------------------------------------------------

    @staticmethod
    def validate_status(status: str) -> bool:
        """Retorna True se o status for um dos valores permitidos."""
        return status in VALID_STATUSES

    @staticmethod
    def validate_priority(priority: int) -> bool:
        """Retorna True se a prioridade estiver entre 1 e 3."""
        return priority in VALID_PRIORITIES

    # ------------------------------------------------------------------
    # Serialização
    # ------------------------------------------------------------------

    def to_dict(self) -> dict:
        """Retorna a tarefa como dicionário JSON-serializável."""
        return {
            "id":          self.id,
            "title":       self.title,
            "description": self.description,
            "status":      self.status,
            "priority":    self.priority,
            "deadline":    self.deadline.isoformat() if self.deadline else None,
            "user_id":     self.user_id,
            "created_at":  self.created_at.isoformat(),
            "updated_at":  self.updated_at.isoformat(),
        }

    def __repr__(self) -> str:
        return f"<Task {self.id}: {self.title[:30]}>"

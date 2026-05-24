# src/models/user.py
# Modelo de usuário — representa a tabela 'users' no banco de dados

from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from src.database import db


class User(db.Model):
    """
    Modelo de Usuário.
    Perfis disponíveis: 'user' (padrão) e 'manager' (acesso a relatórios).
    """
    __tablename__ = "users"

    id         = db.Column(db.Integer, primary_key=True)
    name       = db.Column(db.String(100), nullable=False)
    email      = db.Column(db.String(120), unique=True, nullable=False)
    password   = db.Column(db.String(256), nullable=False)   # hash bcrypt
    profile    = db.Column(db.String(20), default="user")    # 'user' | 'manager'
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Relacionamentos
    tasks         = db.relationship("Task", back_populates="user", cascade="all, delete-orphan")
    notifications = db.relationship("Notification", back_populates="user", cascade="all, delete-orphan")

    # ------------------------------------------------------------------
    # Métodos de senha
    # ------------------------------------------------------------------

    def set_password(self, plain_password: str) -> None:
        """Gera e armazena o hash da senha."""
        self.password = generate_password_hash(plain_password)

    def check_password(self, plain_password: str) -> bool:
        """Verifica se a senha fornecida corresponde ao hash armazenado."""
        return check_password_hash(self.password, plain_password)

    # ------------------------------------------------------------------
    # Serialização
    # ------------------------------------------------------------------

    def to_dict(self) -> dict:
        """Retorna o usuário como dicionário (sem expor a senha)."""
        return {
            "id":         self.id,
            "name":       self.name,
            "email":      self.email,
            "profile":    self.profile,
            "created_at": self.created_at.isoformat(),
        }

    def __repr__(self) -> str:
        return f"<User {self.email}>"

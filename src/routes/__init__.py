# src/routes/__init__.py
from src.routes.auth import auth_bp
from src.routes.tasks import tasks_bp
from src.routes.notifications import notifications_bp

__all__ = ["auth_bp", "tasks_bp", "notifications_bp"]

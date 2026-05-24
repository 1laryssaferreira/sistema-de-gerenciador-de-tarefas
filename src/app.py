# src/app.py
# Ponto de entrada da aplicação TaskFlow
# Usa o padrão Application Factory para facilitar testes e configuração

import os
from flask import Flask, jsonify
from src.database import db


def create_app(config: dict = None) -> Flask:
    """
    Application Factory — cria e configura a instância do Flask.

    Args:
        config: Dicionário de configurações opcionais.
                Útil para injetar configurações de teste (ex: banco em memória).

    Returns:
        Instância configurada do Flask.
    """
    app = Flask(__name__)

    # ── Configurações padrão ──────────────────────────────────────────
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
        "DATABASE_URL", "sqlite:///taskflow.db"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "taskflow-secret-dev-key-change-in-prod")
    app.config["JSON_SORT_KEYS"] = False

    # Sobrescreve configurações se fornecidas (útil em testes)
    if config:
        app.config.update(config)

    # ── Inicializa extensões ──────────────────────────────────────────
    db.init_app(app)

    # ── Registra blueprints (rotas) ───────────────────────────────────
    from src.routes.auth          import auth_bp
    from src.routes.tasks         import tasks_bp
    from src.routes.notifications import notifications_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(tasks_bp)
    app.register_blueprint(notifications_bp)

    # ── Cria tabelas no banco de dados ────────────────────────────────
    with app.app_context():
        # Importa modelos para garantir que SQLAlchemy os registre
        from src.models import User, Task, Notification  # noqa: F401
        db.create_all()

    # ── Rota de health check ──────────────────────────────────────────
    @app.route("/health")
    def health():
        """Endpoint de verificação de saúde — usado pelo GitHub Actions e monitoramento."""
        return jsonify({"status": "ok", "project": "TaskFlow — TechFlow Solutions"}), 200

    # ── Handler de erros globais ──────────────────────────────────────
    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "Endpoint não encontrado"}), 404

    @app.errorhandler(405)
    def method_not_allowed(e):
        return jsonify({"error": "Método HTTP não permitido"}), 405

    @app.errorhandler(500)
    def internal_error(e):
        return jsonify({"error": "Erro interno do servidor"}), 500

    return app


# ── Execução direta (desenvolvimento) ────────────────────────────────
if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, host="0.0.0.0", port=5000)

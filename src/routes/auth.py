# src/routes/auth.py
# Rotas de autenticação: registro e login de usuários

from flask import Blueprint, request, jsonify
from src.database import db
from src.models.user import User
from src.utils.auth_helper import generate_token

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.route("/register", methods=["POST"])
def register():
    """
    Cadastra um novo usuário.

    Body JSON:
        name     (str, obrigatório)
        email    (str, obrigatório, único)
        password (str, obrigatório, mín. 6 caracteres)
        profile  (str, opcional: 'user' | 'manager', padrão 'user')

    Returns:
        201 — usuário criado com sucesso
        400 — dados inválidos ou e-mail já cadastrado
    """
    data = request.get_json(silent=True) or {}

    # Validação dos campos obrigatórios
    name     = data.get("name", "").strip()
    email    = data.get("email", "").strip().lower()
    password = data.get("password", "")
    profile  = data.get("profile", "user")

    if not name:
        return jsonify({"error": "O campo 'name' é obrigatório"}), 400
    if not email or "@" not in email:
        return jsonify({"error": "E-mail inválido"}), 400
    if len(password) < 6:
        return jsonify({"error": "A senha deve ter pelo menos 6 caracteres"}), 400
    if profile not in ("user", "manager"):
        return jsonify({"error": "Perfil inválido. Use 'user' ou 'manager'"}), 400

    # Verifica se o e-mail já está em uso
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "E-mail já cadastrado"}), 400

    # Cria e persiste o usuário
    user = User(name=name, email=email, profile=profile)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    return jsonify({
        "message": "Usuário cadastrado com sucesso",
        "user":    user.to_dict(),
    }), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    """
    Autentica um usuário e retorna um token JWT.

    Body JSON:
        email    (str, obrigatório)
        password (str, obrigatório)

    Returns:
        200 — token JWT + dados do usuário
        400 — campos ausentes
        401 — credenciais inválidas
    """
    data = request.get_json(silent=True) or {}

    email    = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({"error": "E-mail e senha são obrigatórios"}), 400

    # Busca o usuário pelo e-mail
    user = User.query.filter_by(email=email).first()

    # Verifica existência e senha
    if not user or not user.check_password(password):
        return jsonify({"error": "Credenciais inválidas"}), 401

    # Gera e retorna o token JWT
    token = generate_token(user.id)

    return jsonify({
        "message": "Login realizado com sucesso",
        "token":   token,
        "user":    user.to_dict(),
    }), 200

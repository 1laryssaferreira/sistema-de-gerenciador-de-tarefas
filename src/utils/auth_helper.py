# src/utils/auth_helper.py
# Funções utilitárias para geração e validação de tokens JWT

import os
import jwt
from datetime import datetime, timedelta, timezone
from functools import wraps
from flask import request, jsonify, g

# Chave secreta — em produção, usar variável de ambiente
SECRET_KEY = os.getenv("SECRET_KEY", "taskflow-secret-dev-key-change-in-prod")
TOKEN_EXPIRY_HOURS = 24


def generate_token(user_id: int) -> str:
    """
    Gera um token JWT com expiração de 24 horas.

    Args:
        user_id: ID do usuário autenticado.

    Returns:
        Token JWT assinado como string.
    """
    payload = {
        "user_id": user_id,
        "exp":     datetime.now(timezone.utc) + timedelta(hours=TOKEN_EXPIRY_HOURS),
        "iat":     datetime.now(timezone.utc),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")


def decode_token(token: str) -> dict:
    """
    Decodifica e valida um token JWT.

    Args:
        token: Token JWT como string.

    Returns:
        Payload decodificado.

    Raises:
        jwt.ExpiredSignatureError: Token expirado.
        jwt.InvalidTokenError: Token inválido.
    """
    return jwt.decode(token, SECRET_KEY, algorithms=["HS256"])


def login_required(f):
    """
    Decorator que protege rotas, exigindo um token JWT válido no header.
    Uso: @login_required acima da função da rota.

    O ID do usuário autenticado fica disponível em g.user_id dentro da rota.
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")

        # Espera o formato: "Bearer <token>"
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Token de autenticação não fornecido"}), 401

        token = auth_header.split(" ", 1)[1]

        try:
            payload = decode_token(token)
            g.user_id = payload["user_id"]
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Token expirado. Faça login novamente."}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Token inválido"}), 401

        return f(*args, **kwargs)

    return decorated

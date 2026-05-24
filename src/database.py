# database.py
# Configuração central do SQLAlchemy — compartilhada por todos os modelos

from flask_sqlalchemy import SQLAlchemy

# Instância única do ORM — importada em todos os modelos e na app
db = SQLAlchemy()

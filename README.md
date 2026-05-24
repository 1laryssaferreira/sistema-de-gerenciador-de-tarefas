# TaskFlow — Sistema de Gerenciamento de Tarefas

> Projeto desenvolvido para a disciplina de **Engenharia de Software** — UniFECAF  
> Empresa fictícia: **TechFlow Solutions**  
> Cliente: Startup de logística

---

## 📋 Objetivo

Sistema web de gerenciamento de tarefas baseado em metodologias ágeis, permitindo:
- Acompanhar o fluxo de trabalho em tempo real (Kanban)
- Priorizar tarefas críticas
- Monitorar o desempenho da equipe
- Receber notificações automáticas de prazos

---

## 🗂️ Escopo Inicial

- Autenticação de usuários (login/logout com JWT)
- CRUD completo de tarefas
- Gestão de status Kanban (A Fazer → Em Progresso → Concluído)
- Testes automatizados com Pytest
- Pipeline CI/CD com GitHub Actions

---

## 🔄 Mudança de Escopo

**Data:** Sprint 2 — Semana 2  
**Solicitante:** Product Owner (cliente)  
**Descrição:** Durante a Sprint 2, o cliente identificou que a equipe perdia prazos críticos por falta de alertas proativos. Foi solicitada a adição de um **módulo de notificações automáticas**.

**Justificativa:** O esforço estimado era baixo (2 dias), enquanto o valor entregue era alto — resolvia diretamente uma dor operacional identificada em produção. Seguindo os princípios do Manifesto Ágil (*resposta à mudança sobre seguir um plano*), a feature foi incorporada na Sprint 3.

**Impacto técnico:**
- Nova classe `Notificacao` no modelo de dados
- Novo endpoint `POST /api/notifications`
- Novo card no Kanban
- Atualização dos diagramas UML

---

## 🛠️ Tecnologias

| Camada | Tecnologia |
|--------|-----------|
| Backend | Python 3.11 + Flask |
| Banco de Dados | SQLite (dev) / PostgreSQL (prod) |
| ORM | SQLAlchemy |
| Autenticação | JWT (PyJWT) |
| Testes | Pytest + pytest-cov |
| CI/CD | GitHub Actions |

---

## 📁 Estrutura de Diretórios

```
taskflow/
├── src/
│   ├── models/         # Modelos de dados (ORM)
│   │   ├── user.py
│   │   ├── task.py
│   │   └── notification.py
│   ├── routes/         # Endpoints da API REST
│   │   ├── auth.py
│   │   ├── tasks.py
│   │   └── notifications.py
│   ├── utils/          # Utilitários
│   │   └── auth_helper.py
│   ├── database.py     # Configuração do banco
│   └── app.py          # Ponto de entrada da aplicação
├── tests/
│   ├── test_auth.py
│   ├── test_tasks.py
│   └── test_notifications.py
├── docs/               # Documentação adicional
├── .github/
│   └── workflows/
│       └── ci.yml      # Pipeline GitHub Actions
├── requirements.txt
└── README.md
```

---

## ⚙️ Como Executar

### 1. Clone o repositório
```bash
git clone https://github.com/seu-usuario/taskflow.git
cd taskflow
```

### 2. Crie o ambiente virtual
```bash
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows
```

### 3. Instale as dependências
```bash
pip install -r requirements.txt
```

### 4. Execute a aplicação
```bash
python src/app.py
```

A API estará disponível em `http://localhost:5000`

### 5. Execute os testes
```bash
pytest tests/ -v --cov=src --cov-report=term-missing
```

---

## 🔌 Endpoints da API

| Método | Rota | Descrição | Auth |
|--------|------|-----------|------|
| POST | `/api/auth/register` | Cadastrar usuário | ❌ |
| POST | `/api/auth/login` | Login + retorna JWT | ❌ |
| GET | `/api/tasks` | Listar tarefas do usuário | ✅ |
| POST | `/api/tasks` | Criar nova tarefa | ✅ |
| GET | `/api/tasks/<id>` | Buscar tarefa por ID | ✅ |
| PUT | `/api/tasks/<id>` | Atualizar tarefa | ✅ |
| DELETE | `/api/tasks/<id>` | Excluir tarefa | ✅ |
| PATCH | `/api/tasks/<id>/status` | Alterar status (Kanban) | ✅ |
| GET | `/api/notifications` | Listar notificações | ✅ |
| PATCH | `/api/notifications/<id>/read` | Marcar como lida | ✅ |

---

## 📊 Metodologia

- **Scrum + Kanban (Scrumban)**
- 3 Sprints de 1 semana cada
- Backlog priorizado com técnica MoSCoW
- Daily Standups + Sprint Reviews
- Quadro Kanban no GitHub Projects

---

## 👥 Equipe

| Papel | Responsabilidade |
|-------|-----------------|
| Product Owner | Priorização do backlog e validação com cliente |
| Scrum Master | Facilitação das cerimônias e remoção de impedimentos |
| Dev Team | Desenvolvimento, testes e documentação |

# banco_com_schemas

API REST multi-tenant construída com **FastAPI**, **SQLAlchemy** (async) e **PostgreSQL**, utilizando isolamento por **schemas** do PostgreSQL para separação completa dos dados de cada empresa (tenant).

---

## Índice

- [Visão Geral](#visão-geral)
- [Arquitetura Multi-Tenant](#arquitetura-multi-tenant)
- [Tecnologias](#tecnologias)
- [Estrutura do Projeto](#estrutura-do-projeto)
- [Configuração](#configuração)
- [Instalação e Execução](#instalação-e-execução)
- [Endpoints da API](#endpoints-da-api)
- [Autenticação e Segurança](#autenticação-e-segurança)
- [Testes](#testes)
- [Docker](#docker)

---

## Visão Geral

Sistema backend base que implementa:

- **Multi-tenancy por schema**: cada empresa possui seu próprio schema no PostgreSQL, garantindo isolamento total dos dados.
- **Autenticação JWT**: login via OAuth2 com geração de tokens JWT (Bearer).
- **Criptografia de e-mail**: e-mails são armazenados criptografados (AES-GCM) na tabela pública e em texto plano apenas dentro do schema do tenant.
- **Hash de senhas**: senhas são armazenadas com hash bcrypt.
- **CRUD de Empresas e Usuários**: endpoints REST para criação e listagem.
- **Inicialização automática**: na primeira execução, cria automaticamente a primeira empresa e usuário administrador.

---

## Arquitetura Multi-Tenant

```
PostgreSQL
├── public (schema)
│   └── public_users        # Tabela de autenticação cross-tenant
│       ├── email_hash       # SHA-256 do e-mail (busca rápida)
│       ├── email_enc        # E-mail criptografado (AES-GCM)
│       ├── password_hash    # Hash bcrypt da senha
│       └── company_id       # UUID da empresa/tenant
│
├── <uuid-empresa-1> (schema)
│   ├── company              # Dados da empresa
│   └── user                 # Usuários da empresa
│
├── <uuid-empresa-2> (schema)
│   ├── company
│   └── user
└── ...
```

**Fluxo de autenticação:**
1. O usuário faz login com e-mail e senha.
2. O sistema busca na tabela `public_users` pelo hash do e-mail.
3. Verifica a senha com bcrypt.
4. Gera um token JWT contendo o e-mail e o `company_id`.
5. Nas requisições autenticadas, o token é decodificado e o `search_path` do PostgreSQL é alterado para o schema do tenant.

---

## Tecnologias

| Tecnologia | Versão | Uso |
|---|---|---|
| Python | >= 3.13 | Linguagem principal |
| FastAPI | >= 0.128 | Framework web assíncrono |
| SQLAlchemy | >= 2.0 | ORM assíncrono |
| asyncpg | >= 0.31 | Driver PostgreSQL assíncrono |
| PostgreSQL | 16 | Banco de dados |
| Pydantic | v2 | Validação de dados e schemas |
| PyJWT | >= 2.11 | Geração e validação de tokens JWT |
| bcrypt | >= 5.0 | Hash de senhas |
| cryptography | >= 46.0 | Criptografia AES-GCM de e-mails |
| uv | - | Gerenciador de dependências |
| Docker | - | Containerização |
| uuid-utils | >= 0.14 | Geração de UUIDv7 (ordenável por tempo) |
| Ruff | >= 0.15 | Linter e formatador |
| pytest | >= 9.0 | Framework de testes |

---

## Estrutura do Projeto

```
banco_com_schemas/
├── src/
│   ├── __init__.py
│   ├── api.py              # Aplicação FastAPI, roteadores e endpoints
│   ├── constants.py         # Configurações e constantes (pydantic-settings)
│   ├── database.py          # Engine, sessões, gerenciamento de schemas
│   ├── models.py            # Modelos ORM (User, PublicUser, Company)
│   ├── repositories.py      # Repositórios de acesso a dados (CRUD)
│   ├── schemas.py           # Schemas Pydantic (entrada/saída da API)
│   ├── security.py          # Autenticação JWT e gerenciamento de sessão
│   └── utils.py             # Utilitários de criptografia e hashing
├── tests/
│   ├── __init__.py
│   ├── test_api.py          # Testes dos endpoints da API
│   ├── test_security.py     # Testes de autenticação e tokens
│   └── test_utils.py        # Testes de utilitários (hash, criptografia)
├── .env_example             # Exemplo de variáveis de ambiente
├── Dockerfile               # Imagem Docker da aplicação
├── docker-compose.yml       # Compose para produção (API + PostgreSQL)
├── docker-compose.test.yml  # Compose para banco de testes
├── Makefile                 # Atalhos para comandos comuns
├── pyproject.toml           # Configuração do projeto e dependências
├── ruff.toml                # Configuração do linter Ruff
└── uvicorn_logging_config.json  # Configuração de logging do Uvicorn
```

---

## Configuração

Copie o arquivo `.env_example` para `.env` e preencha os valores:

```bash
cp .env_example .env
```

### Variáveis de Ambiente

| Variável | Descrição | Exemplo |
|---|---|---|
| `DB_HOST` | Host do PostgreSQL | `localhost` |
| `DB_PASSWORD` | Senha do PostgreSQL | `password` |
| `DB_USER` | Usuário do PostgreSQL | `postgres` |
| `DB_NAME` | Nome do banco de dados | `postgres` |
| `SECRET_KEY` | Chave secreta para assinatura JWT | `minha-chave-secreta` |
| `ALGORITHM` | Algoritmo JWT | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Tempo de expiração do token (minutos) | `1440` |
| `APP_AES_KEY` | Chave AES-256 em base64 para criptografia de e-mails | `base64...` |
| `FIRST_USER_EMAIL` | E-mail do primeiro usuário administrador | `admin@example.com` |
| `FIRST_USER_PASSWORD` | Senha do primeiro usuário administrador | `1234` |
| `FIRST_USER_CPF` | CPF do primeiro usuário administrador | `00000000000` |

---

## Instalação e Execução

### Pré-requisitos

- Python >= 3.13
- [uv](https://github.com/astral-sh/uv) (gerenciador de dependências)
- PostgreSQL 16 (ou Docker)

### Instalação local

```bash
# Criar e ativar ambiente virtual
uv venv
source .venv/bin/activate

# Instalar dependências
uv sync
```

### Executar a API

```bash
# Subir o PostgreSQL via Docker
docker-compose -f docker-compose.yml up -d postgres

# Executar a API localmente
uvicorn src.api:app --host 0.0.0.0 --port 8000 --reload
```

### Executar via Docker Compose

```bash
make compose
```

A API estará disponível em `http://localhost:8009`.

---

## Endpoints da API

### Health Check

| Método | Rota | Descrição | Autenticação |
|---|---|---|---|
| `GET` | `/` | Verificação de saúde da API | Não |

### Autenticação

| Método | Rota | Descrição | Autenticação |
|---|---|---|---|
| `POST` | `/api/token` | Login (retorna token JWT) | Não |
| `GET` | `/api/users/me/` | Dados do usuário autenticado | Sim (Bearer) |

### Empresas

| Método | Rota | Descrição | Autenticação |
|---|---|---|---|
| `GET` | `/api/v1/companies` | Listar empresas do tenant | Sim (Bearer) |
| `POST` | `/api/v1/companies` | Criar nova empresa | Sim (Bearer) |

### Usuários

| Método | Rota | Descrição | Autenticação |
|---|---|---|---|
| `GET` | `/api/v1/users` | Listar usuários da empresa | Sim (Bearer) |
| `POST` | `/api/v1/users` | Criar novo usuário | Sim (Bearer) |

### Documentação Interativa

- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

---

## Autenticação e Segurança

### Fluxo de Login

```bash
# Obter token
curl -X POST http://localhost:8000/api/token \
  -d "username=admin@example.com&password=1234"

# Resposta
{
  "access_token": "eyJhbGciOi...",
  "token_type": "bearer"
}

# Usar token nas requisições
curl -H "Authorization: Bearer eyJhbGciOi..." \
  http://localhost:8000/api/v1/users
```

### Mecanismos de Segurança

- **Senhas**: hash bcrypt (via biblioteca bcrypt diretamente)
- **E-mails na tabela pública**: criptografados com AES-256-GCM + hash SHA-256 para busca
- **Tokens**: JWT assinado com HS256, com tempo de expiração configurável
- **Multi-tenancy**: isolamento completo por schema do PostgreSQL

---

## Testes

### Executar testes

```bash
# Subir banco de testes, rodar pytest e derrubar banco
make test
```

### Executar manualmente

```bash
# Subir banco de testes
make test-db-up

# Rodar testes
TEST_ENV=1 uv run pytest

# Derrubar banco de testes
make test-db-down
```

### Estrutura dos Testes

- **`test_api.py`**: Testes dos endpoints (health check, login success/failure)
- **`test_security.py`**: Testes de criação de token JWT e autenticação de usuários
- **`test_utils.py`**: Testes de hash de e-mail, criptografia/descriptografia e hash de senhas

---

## Docker

### Produção

```bash
# Build e execução com Docker Compose
make compose

# Ou diretamente
docker-compose -f docker-compose.yml --env-file .env up --build -d
```

**Serviços:**
- **api** (`fastapi_app_bcs`): aplicação FastAPI na porta `8009`
- **postgres** (`postgres_db_bcs`): PostgreSQL 16 na porta `5439`

### Testes

```bash
# Subir apenas o banco de testes
make test-db-up

# Derrubar banco de testes
make test-db-down
```

**Serviço:**
- **postgres-test** (`postgres_test_bcs`): PostgreSQL 16 na porta `5432`

### Comandos do Makefile

| Comando | Descrição |
|---|---|
| `make compose` | Build e execução com Docker Compose |
| `make test` | Executa testes (sobe banco, roda pytest, derruba banco) |
| `make test-db-up` | Sobe banco de testes |
| `make test-db-down` | Derruba banco de testes |
| `make ruff` | Formata e verifica o código com Ruff |
| `make install` | Instala dependências com uv |
| `make activate` | Cria ambiente virtual |
| `make docker-clean` | Limpa recursos Docker não utilizados |

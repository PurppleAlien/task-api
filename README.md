# Task API

REST API de gestión de tareas con autenticación JWT, roles de usuario, PostgreSQL y Docker.

```
FastAPI · PostgreSQL · SQLAlchemy 2.0 · Alembic · Docker · pytest
```

![Swagger UI de Task API](docs/swagger.png)

> Documentación interactiva (Swagger UI / OpenAPI 3.1) generada automáticamente en `/docs`.

---

## Descripción

Backend profesional que implementa un sistema multi-usuario de tareas con:

- **Autenticación stateless** — Access token (30 min) + Refresh token (7 días)
- **Roles RBAC** — `admin` y `user` con permisos diferenciados
- **CRUD de tareas** con filtros por status y prioridad
- **Aislamiento por usuario** — un usuario no puede ver tareas de otro
- **22 pruebas automatizadas** con pytest + SQLite in-memory
- **Migraciones reproducibles** con Alembic
- **Documentación automática** via Swagger UI y ReDoc

---

## Stack

| Capa | Tecnología |
|------|-----------|
| Framework | FastAPI 0.115 |
| ORM | SQLAlchemy 2.0 (async) |
| Base de datos | PostgreSQL 16 |
| Migraciones | Alembic 1.14 |
| Autenticación | JWT (python-jose) + bcrypt |
| Validación | Pydantic v2 |
| Pruebas | pytest + httpx + aiosqlite |
| Infraestructura | Docker + Docker Compose |

---

## Inicio rápido

### Con Docker (recomendado)

```bash
git clone <repo-url>
cd task-api
docker compose up --build
```

La API estará disponible en:
- **http://localhost:8000/docs** — Swagger UI
- **http://localhost:8000/redoc** — ReDoc

### Sin Docker

```bash
# 1. Entorno virtual
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. Variables de entorno
cp .env.example .env
# Editar .env con tu DATABASE_URL apuntando a PostgreSQL local

# 3. Migraciones
alembic upgrade head

# 4. Servidor
uvicorn app.main:app --reload
```

---

## Variables de entorno

```bash
# .env.example
DATABASE_URL=postgresql+asyncpg://taskuser:taskpass@localhost:5432/taskdb
SECRET_KEY=your-super-secret-key-min-32-chars
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7
DEBUG=false
```

---

## Endpoints

### Autenticación

| Método | Ruta | Auth | Descripción |
|--------|------|------|-------------|
| `POST` | `/auth/register` | — | Crear cuenta |
| `POST` | `/auth/login` | — | Login → devuelve tokens |
| `POST` | `/auth/refresh` | — | Renovar access token |
| `GET` | `/auth/me` | ✓ | Perfil del usuario actual |

### Usuarios

| Método | Ruta | Auth | Descripción |
|--------|------|------|-------------|
| `GET` | `/users/me` | User | Ver perfil propio |
| `PUT` | `/users/me` | User | Actualizar perfil |
| `GET` | `/users` | Admin | Listar todos los usuarios |
| `GET` | `/users/{id}` | Admin | Ver usuario por ID |
| `DELETE` | `/users/{id}` | Admin | Eliminar usuario |

### Tareas

| Método | Ruta | Auth | Descripción |
|--------|------|------|-------------|
| `GET` | `/tasks` | User | Listar tareas (con filtros) |
| `POST` | `/tasks` | User | Crear tarea |
| `GET` | `/tasks/{id}` | User | Ver tarea |
| `PUT` | `/tasks/{id}` | User | Actualizar tarea |
| `DELETE` | `/tasks/{id}` | User | Eliminar tarea |

**Filtros disponibles en `GET /tasks`:**

```
?status=pending|in_progress|done|cancelled
?priority=low|medium|high
?skip=0&limit=20
```

---

## Flujo de uso

```bash
# 1. Registrar usuario
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"user@test.com","username":"myuser","password":"pass1234"}'

# 2. Login
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@test.com","password":"pass1234"}'
# → {"access_token": "eyJ...", "refresh_token": "eyJ...", "token_type": "bearer"}

# 3. Crear tarea
curl -X POST http://localhost:8000/tasks \
  -H "Authorization: Bearer eyJ..." \
  -H "Content-Type: application/json" \
  -d '{"title":"Deploy API","priority":"high","due_date":"2025-05-01"}'

# 4. Listar tareas con filtro
curl http://localhost:8000/tasks?status=pending \
  -H "Authorization: Bearer eyJ..."
```

---

## Estructura del proyecto

```
task-api/
+-- app/
|   +-- main.py            # FastAPI app, CORS, routers
|   +-- config.py          # Settings via pydantic-settings
|   +-- database.py        # Async engine + get_db
|   +-- dependencies.py    # get_current_user, require_admin
|   +-- models/            # SQLAlchemy ORM models
|   +-- schemas/           # Pydantic request/response schemas
|   +-- routers/           # auth, users, tasks
|   +-- utils/security.py  # bcrypt + JWT
+-- alembic/               # Migraciones de base de datos
+-- tests/                 # 22 pruebas automatizadas
+-- Dockerfile
+-- docker-compose.yml
+-- requirements.txt
```

---

## Pruebas

```bash
# Instalar dependencias
pip install -r requirements.txt

# Ejecutar suite completa
pytest tests/ -v

# Resultado esperado
# 22 passed
```

La suite usa **SQLite in-memory** vía `aiosqlite`, sin necesidad de PostgreSQL.

**Cobertura:**
- Registro, login, refresh, tokens inválidos
- CRUD de tareas con autenticación
- Filtros por status y prioridad
- Aislamiento entre usuarios
- Casos de error (404, 401, 400, 422)

---

## Modelos de datos

```
User
+-- id, email (unique), username (unique)
+-- hashed_password, role (admin|user)
+-- is_active, created_at, updated_at
+-- tasks → [Task]

Task
+-- id, title, description
+-- status (pending|in_progress|done|cancelled)
+-- priority (low|medium|high)
+-- due_date (opcional)
+-- owner_id → FK users.id CASCADE
+-- created_at, updated_at
```

---

## Documentación técnica

La documentación completa del proyecto (arquitectura, modelos, endpoints, seguridad, pruebas) está disponible en:

```
docs/documentation.pdf   ← 29 páginas en LaTeX
```

---

## Seguridad

- Contraseñas hasheadas con **bcrypt** (salt aleatorio por defecto)
- JWT firmado con **HS256** — payload mínimo (solo `sub` y `type`)
- Verificación de tipo de token — un refresh token no puede usarse como access token
- Validación de entrada en todos los endpoints via Pydantic v2
- Aislamiento de datos — un usuario solo puede operar sus propias tareas

---

## Autor

**PurppleAlien** — [@PurppleAlien](https://github.com/PurppleAlien)

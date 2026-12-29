# Task Manager Pro

Semester Project – Team Project IT, Vistula University.

**Live application:** https://task-manager-pro-2lzy.onrender.com

> The app runs on Render's free plan, which puts the server to sleep after 15 minutes without traffic. The first visit after a break can take up to about a minute – after that it is fast.

**Demo account for testing:** username `demo`, password `demo1234` (you can also create your own account on the login screen).

| | |
|---|---|
| **Authors** | Artem Martynov (72661), Yan Ahafonov (71604) |
| **Repository** | https://github.com/vistula-team-project-72661/task-manager-pro |
| **API documentation (Swagger UI)** | https://task-manager-pro-2lzy.onrender.com/docs |
| **Backend** | Python 3.12, FastAPI, SQLAlchemy (SQL queries) |
| **Database** | PostgreSQL (Neon) in production, SQLite locally |
| **Frontend** | HTML, CSS, JavaScript (no frameworks) |
| **Hosting** | Render (application), Neon (database) |

## Description

Task Manager Pro is a web application for organising work into projects and tasks. Every user has a private account, creates projects (for example "University", "Home") and adds tasks to them with a priority, a status and a deadline. The application shows which tasks are overdue and how much of each project is finished.

### Main features

- **Accounts:** registration, login, logout. Passwords are stored as salted PBKDF2-SHA256 hashes, never in plain text.
- **Private data:** every user sees and changes only their own projects and tasks.
- **Projects:** create, rename, delete (deleting a project also deletes its tasks), number of tasks per project.
- **Tasks:** create, edit, delete; title, description, priority (low / medium / high), status (to do / in progress / done), optional deadline.
- **Quick status change** directly in the task table.
- **Filters and search:** by project, status, priority and text in the title.
- **Sorting:** newest first, by deadline (tasks without a deadline at the end), by priority, by title.
- **Overdue tasks** are highlighted in red.
- **Statistics:** number of tasks per status and priority, number of overdue tasks, percentage of finished tasks and a progress bar for every project – calculated with SQL (`GROUP BY`, `LEFT JOIN`, `CASE`).
- **Validation** of all input on the backend, readable error messages in the interface.

## Team members and contributions

| Member | Contribution |
|---|---|
| **Artem Martynov (72661)** | Project setup and architecture, database schema, authentication (registration, login, sessions, password hashing), projects and tasks REST API (CRUD, filters, search, sorting), web interface, deployment on Render and Neon, GitHub Actions CI, documentation. |
| **Yan Ahafonov (71604)** | Statistics module: `/api/stats` endpoint with SQL aggregation queries (tasks by status and priority, overdue tasks, progress per project), statistics panel in the web interface (`static/stats.js`), automated tests for statistics (`tests/test_stats.py`), code review of pull requests. |

Collaboration is visible in the Git history and the pull requests of this repository.

## Architecture

```mermaid
flowchart LR
    Browser["Browser<br/>index.html + app.js + stats.js"]
    subgraph Render["Render (FastAPI app)"]
        Main["main.py"]
        Auth["routers/auth.py"]
        Projects["routers/projects.py"]
        Tasks["routers/tasks.py"]
        Stats["routers/stats.py"]
        Security["security.py<br/>(hashing, token check)"]
        DBmod["database.py<br/>(tables, connection)"]
    end
    Neon[("PostgreSQL<br/>Neon")]

    Browser -- "REST API, JSON<br/>Authorization: Bearer token" --> Main
    Main --> Auth & Projects & Tasks & Stats
    Auth & Projects & Tasks & Stats --> Security
    Auth & Projects & Tasks & Stats --> DBmod
    DBmod -- SQL --> Neon
```

- The **frontend** is static HTML/CSS/JavaScript served by the same FastAPI application. It talks to the backend only through the REST API using `fetch`.
- After login the backend returns a random **token** (64 hex characters). The browser keeps it in `localStorage` and sends it in the `Authorization: Bearer ...` header. `security.get_current_user` checks the token in the `sessions` table for every protected endpoint.
- The **backend** is split into routers (one file per resource), `schemas.py` (validation with Pydantic), `security.py` and `database.py`.
- Every SQL query that reads or changes data filters by the logged-in user (`p.user_id = :uid`), so users cannot access other users' data.
- All SQL queries use **parameters** (`:name`), never string concatenation of user input. The sort order is chosen from a fixed dictionary (`SORT_OPTIONS`) – protection against SQL injection.

### Database schema

```mermaid
erDiagram
    USERS ||--o{ SESSIONS : has
    USERS ||--o{ PROJECTS : owns
    PROJECTS ||--o{ TASKS : contains

    USERS {
        int id PK
        string username UK
        string password_hash
        string created_at
    }
    SESSIONS {
        string token PK
        int user_id FK
        string created_at
    }
    PROJECTS {
        int id PK
        int user_id FK
        string name
        string description
        string created_at
    }
    TASKS {
        int id PK
        int project_id FK
        string title
        string description
        string status "todo | in_progress | done"
        string priority "low | medium | high"
        string due_date "YYYY-MM-DD or NULL"
        string created_at
    }
```

Tables are created automatically on startup (`database.init_db`). An empty database also gets the demo account with two projects and five tasks.

## REST API

All endpoints except `/api/health`, `/api/auth/register` and `/api/auth/login` require the header `Authorization: Bearer <token>`.

| Method | Endpoint | Description | Success | Errors |
|---|---|---|---|---|
| GET | `/api/health` | health check | 200 | |
| POST | `/api/auth/register` | create an account, returns a token | 201 | 409, 422 |
| POST | `/api/auth/login` | log in, returns a token | 200 | 401, 422 |
| POST | `/api/auth/logout` | delete the current token | 204 | 401 |
| GET | `/api/auth/me` | current user | 200 | 401 |
| GET | `/api/projects` | list of own projects with task count | 200 | 401 |
| POST | `/api/projects` | create a project | 201 | 401, 422 |
| GET | `/api/projects/{id}` | one project | 200 | 401, 404 |
| PUT | `/api/projects/{id}` | rename / change description | 200 | 401, 404, 422 |
| DELETE | `/api/projects/{id}` | delete a project and its tasks | 204 | 401, 404 |
| GET | `/api/tasks` | list of tasks with filters (see below) | 200 | 401, 422 |
| POST | `/api/tasks` | create a task | 201 | 401, 404, 422 |
| GET | `/api/tasks/{id}` | one task | 200 | 401, 404 |
| PUT | `/api/tasks/{id}` | update a task | 200 | 401, 404, 422 |
| PATCH | `/api/tasks/{id}/status` | change only the status | 200 | 401, 404, 422 |
| DELETE | `/api/tasks/{id}` | delete a task | 204 | 401, 404 |
| GET | `/api/stats` | statistics of the current user | 200 | 401 |

Query parameters of `GET /api/tasks` (all optional, can be combined):

| Parameter | Values |
|---|---|
| `project_id` | id of a project |
| `status` | `todo`, `in_progress`, `done` |
| `priority` | `low`, `medium`, `high` |
| `search` | text contained in the title (case-insensitive) |
| `sort` | `created` (default), `due_date`, `priority`, `title` |

Interactive documentation, where every endpoint can be tried: **https://task-manager-pro-2lzy.onrender.com/docs**

### Examples

**Log in**
```bash
curl -X POST https://task-manager-pro-2lzy.onrender.com/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "demo", "password": "demo1234"}'
```
```json
{ "token": "3f9c1b...e07a", "username": "demo" }
```
In the next examples, `TOKEN` is the value of `token`.

**Create a project**
```bash
curl -X POST https://task-manager-pro-2lzy.onrender.com/api/projects \
  -H "Authorization: Bearer TOKEN" -H "Content-Type: application/json" \
  -d '{"name": "Thesis", "description": "Engineering thesis"}'
```
```json
{ "id": 3, "name": "Thesis", "description": "Engineering thesis", "created_at": "2026-12-26T12:00:00+00:00", "task_count": 0 }
```

**Create a task**
```bash
curl -X POST https://task-manager-pro-2lzy.onrender.com/api/tasks \
  -H "Authorization: Bearer TOKEN" -H "Content-Type: application/json" \
  -d '{"project_id": 3, "title": "Write chapter 1", "priority": "high", "due_date": "2027-01-15"}'
```
```json
{
  "id": 6, "project_id": 3, "project_name": "Thesis", "title": "Write chapter 1",
  "description": "", "status": "todo", "priority": "high",
  "due_date": "2027-01-15", "created_at": "2026-12-26T12:01:00+00:00"
}
```

**Filter tasks** – high priority tasks containing "chapter", nearest deadline first
```bash
curl "https://task-manager-pro-2lzy.onrender.com/api/tasks?priority=high&search=chapter&sort=due_date" -H "Authorization: Bearer TOKEN"
```

**Change status**
```bash
curl -X PATCH https://task-manager-pro-2lzy.onrender.com/api/tasks/6/status \
  -H "Authorization: Bearer TOKEN" -H "Content-Type: application/json" \
  -d '{"status": "done"}'
```

**Statistics**
```bash
curl https://task-manager-pro-2lzy.onrender.com/api/stats -H "Authorization: Bearer TOKEN"
```
```json
{
  "total": 6,
  "by_status": { "todo": 2, "in_progress": 1, "done": 3 },
  "by_priority": { "low": 1, "medium": 2, "high": 3 },
  "overdue": 1,
  "done_percent": 50,
  "projects": [
    { "id": 1, "name": "University", "total": 3, "done": 1, "percent": 33 },
    { "id": 2, "name": "Home", "total": 2, "done": 1, "percent": 50 },
    { "id": 3, "name": "Thesis", "total": 1, "done": 1, "percent": 100 }
  ]
}
```

### Validation and error handling

| Situation | Response |
|---|---|
| Missing or invalid token | `401 {"detail": "Not logged in"}` / `{"detail": "Invalid or expired token"}` |
| Wrong username or password | `401 {"detail": "Wrong username or password"}` (same message for both, so usernames cannot be guessed) |
| Username already taken | `409 {"detail": "Username already taken"}` |
| Project / task does not exist **or belongs to another user** | `404 {"detail": "Task 6 not found"}` |
| Invalid data | `422` with a list of errors, for example empty title, title longer than 200 characters, priority other than low/medium/high, wrong date format, username shorter than 3 characters or with special characters, password shorter than 6 characters |

The interface shows these messages to the user (for example under the task form).

## Running locally

Requirements: **Python 3.12+** and **Git**. No database installation is needed – without `DATABASE_URL` the app creates a local SQLite file `local.db`.

```bash
git clone https://github.com/vistula-team-project-72661/task-manager-pro.git
cd task-manager-pro
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn main:app --reload
```

Open https://task-manager-pro-2lzy.onrender.com/ and log in as `demo` / `demo1234`. Swagger UI: http://localhost:8000/docs

To use PostgreSQL locally, set the connection string before starting:
```bash
export DATABASE_URL="postgresql://user:password@host/dbname"
```

### Environment variables

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./local.db` | database connection string (Neon PostgreSQL in production) |
| `TEST_DATABASE_URL` | not set | optional empty PostgreSQL database for running the tests |

No secrets are stored in the repository. The production database password exists only in the Render environment variables.

## Tests

```bash
pytest -v
```

23 automated tests (`tests/`) run against a fresh temporary database:

- `test_auth.py` – registration, login, logout, duplicate username, wrong password, validation, protected endpoints, password stored as a hash
- `test_projects.py` – project CRUD, validation, deleting a project deletes its tasks, users cannot see other users' projects
- `test_tasks.py` – task CRUD, status change, validation (5 invalid cases), filters, search, sorting, rejected invalid sort value, users cannot change other users' tasks
- `test_stats.py` – statistics for an empty account, exact counts for status, priority, overdue tasks and project progress

**Continuous integration:** GitHub Actions (`.github/workflows/tests.yml`) runs all tests on every push and pull request – once on SQLite and once on a real PostgreSQL 16 database.

## Deployment

- **Database:** Neon free PostgreSQL (region Frankfurt). Tables and demo data are created automatically on the first start.
- **Application:** Render free web service (region Frankfurt).
  - Build command: `pip install -r requirements.txt`
  - Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
  - Environment variable: `DATABASE_URL` (Neon connection string)
- Every merge to `main` deploys a new version automatically.
- Free Render services sleep after 15 minutes without requests and wake up on the next request (up to about a minute).

## Screenshots

Login screen:

![Login](doc/screenshots/login.png)

Projects, statistics, task form, filters and task list:

![Application](doc/screenshots/app.png)

## Project structure

```
main.py                 creates the FastAPI app, connects routers, serves the web interface
database.py             database connection, table definitions, demo data
schemas.py              data validation (Pydantic models)
security.py             password hashing, tokens, checking the logged-in user
routers/auth.py         /api/auth – register, login, logout, me
routers/projects.py     /api/projects – CRUD
routers/tasks.py        /api/tasks – CRUD, filters, search, sorting, status change
routers/stats.py        /api/stats – statistics (SQL aggregation)
static/index.html       web interface
static/app.js           frontend logic (login, projects, tasks)
static/stats.js         statistics panel
static/style.css        styles
tests/                  automated tests (pytest)
.github/workflows/      GitHub Actions CI
requirements.txt        runtime dependencies
requirements-dev.txt    + tools for local development and tests
```

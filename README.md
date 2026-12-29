# Task Manager Pro

Semester Project – Team Project IT, Vistula University.

Authors: Artem Martynov (72661), Yan Ahafonov (71604)

A web application for managing projects and tasks: user accounts, projects, tasks with priority, status and deadline, filters, search and sorting.

**Stack:** Python 3.12, FastAPI, SQLAlchemy, PostgreSQL (Neon), HTML/CSS/JavaScript, pytest.

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn main:app --reload
```

Open http://localhost:8000 – demo account `demo` / `demo1234`.

Full documentation will be added in a later pull request.

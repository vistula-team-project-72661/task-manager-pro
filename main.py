from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from database import init_db
from routers import auth, projects, stats, tasks

BASE_DIR = Path(__file__).parent

app = FastAPI(
    title="Task Manager Pro",
    description="Team Project IT - Vistula University (72661, 71604)",
    version="1.0.0",
)

init_db()  # create tables + demo account on startup

app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(tasks.router)
app.include_router(stats.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}


# ---------- Web interface ----------
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(BASE_DIR / "static" / "index.html")

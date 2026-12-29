from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

# Allowed values - anything else is rejected with 422
Status = Literal["todo", "in_progress", "done"]
Priority = Literal["low", "medium", "high"]


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=30, pattern=r"^[a-zA-Z0-9_]+$")
    password: str = Field(min_length=6, max_length=100)


class ProjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=500)


class TaskIn(BaseModel):
    project_id: int
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=1000)
    status: Status = "todo"
    priority: Priority = "medium"
    due_date: date | None = None


class StatusIn(BaseModel):
    status: Status

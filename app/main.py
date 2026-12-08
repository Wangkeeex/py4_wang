"""Creates the FastAPI application."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import APP_DIR
from app.db import SessionLocal, engine
from app.errors import register_error_handlers
from app.models import create_tables
from app.routers import api, docs, pages
from app.seed import seed_demo_boards

DESCRIPTION = """
Kanban boards with lanes and tasks. [Back to the boards](/)

A **board** has lanes, and a **lane** has tasks. Deleting a board deletes
its lanes and their tasks; deleting a lane deletes its tasks.

Every request below can be tried: open it and press **Execute**. The ids
of the demo data start at 1, so `board_id = 1`, `lane_id = 1` and
`task_id = 1` work on a fresh database.
"""

TAGS = [
    {"name": "boards", "description": "Boards. A new board gets three lanes."},
    {"name": "lanes", "description": "Lanes (columns) of a board, in order."},
    {"name": "tasks", "description": "Tasks. Each task is in one lane."},
    {"name": "service", "description": "Health check for the hosting."},
]


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    create_tables(engine)
    with SessionLocal() as db:
        seed_demo_boards(db)
    yield


app = FastAPI(
    title="Kanban Board",
    description=DESCRIPTION,
    version="2.0",
    openapi_tags=TAGS,
    docs_url=None,
    lifespan=lifespan,
)
app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")
app.include_router(docs.router)
app.include_router(api.router)
app.include_router(pages.router)
register_error_handlers(app)

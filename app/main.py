"""Creates the FastAPI application."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import APP_DIR
from app.db import SessionLocal, engine
from app.errors import register_error_handlers
from app.models import create_tables
from app.routers import api, pages
from app.seed import seed_demo_boards

DESCRIPTION = """
Kanban boards with lanes and tasks.

A **board** has lanes, and a **lane** has tasks. Deleting a board deletes
its lanes and their tasks; deleting a lane deletes its tasks.
"""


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
    lifespan=lifespan,
)
app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")
app.include_router(api.router)
app.include_router(pages.router)
register_error_handlers(app)

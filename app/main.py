"""Creates the FastAPI application."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import APP_DIR
from app.db import engine
from app.errors import register_error_handlers
from app.models import create_tables
from app.routers import pages


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    create_tables(engine)
    yield


app = FastAPI(title="Kanban Board", lifespan=lifespan)
app.mount(
    "/static", StaticFiles(directory=APP_DIR / "static"), name="static"
)
app.include_router(pages.router)
register_error_handlers(app)

"""Creates the FastAPI application."""

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import APP_DIR
from app.routers import pages

app = FastAPI(title="Kanban Board")
app.mount(
    "/static", StaticFiles(directory=APP_DIR / "static"), name="static"
)
app.include_router(pages.router)

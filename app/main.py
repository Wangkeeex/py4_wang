"""Creates the FastAPI application."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app.config import APP_DIR, settings
from app.db import SessionLocal
from app.errors import register_error_handlers
from app.models import create_tables
from app.routers import account, api, docs, pages
from app.seed import initialize_demo_boards

SESSION_DAYS = 14

DESCRIPTION = """
Kanban boards with lanes and tasks. [Back to the boards](/)

A **user** owns boards, a **board** has lanes, and a **lane** has tasks.
Deleting a board deletes its lanes and their tasks; deleting a lane
deletes its tasks. Each user sees and changes only their own boards:
another user's board, lane or task answers 404.

**Signing in.** Every request except `/api/health`, `/api/users` and
`/api/token` needs a signed-in user, otherwise it answers 401. Two ways:

- If you are signed in on the site, this page already uses your session.
- Or press **Authorize**, enter your name and password, and the page gets
  a personal token from `/api/token` and sends it as
  `Authorization: Bearer <token>`. Tokens can also be made and revoked on
  the account page of the site.
"""

TAGS = [
    {"name": "auth", "description": "Accounts and personal tokens."},
    {"name": "boards", "description": "Boards. A new board gets three lanes."},
    {"name": "lanes", "description": "Lanes (columns) of a board, in order."},
    {"name": "tasks", "description": "Tasks. Each task is in one lane."},
    {"name": "service", "description": "Health check for the hosting."},
]


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    with SessionLocal.begin() as db:
        connection = db.connection()
        # Serialize table creation and seeding across worker starts.
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        create_tables(connection)
        initialize_demo_boards(db)
    yield


app = FastAPI(
    title="Kanban Board",
    description=DESCRIPTION,
    version="3.1",
    openapi_tags=TAGS,
    docs_url=None,
    lifespan=lifespan,
)
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.secret_key,
    session_cookie="kanban_session",
    max_age=SESSION_DAYS * 24 * 60 * 60,
    same_site="lax",
    https_only=settings.secure_cookies,
)
app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")
app.include_router(docs.router)
app.include_router(api.router)
app.include_router(account.router)
app.include_router(pages.router)
register_error_handlers(app)

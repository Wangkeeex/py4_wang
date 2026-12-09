"""Error responses: JSON under /api, pages everywhere else."""

from urllib.parse import urlencode

from fastapi import FastAPI, Request, status
from fastapi.exception_handlers import (
    http_exception_handler,
    request_validation_exception_handler,
)
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, RedirectResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.auth import LoginRequiredError
from app.templating import templates

_PAGES = {
    status.HTTP_403_FORBIDDEN: (
        "The form has expired",
        "Open the page again and repeat what you were doing.",
    ),
    status.HTTP_404_NOT_FOUND: (
        "Page not found",
        "The page, board or task you are looking for does not exist. "
        "It may have been deleted.",
    ),
    status.HTTP_405_METHOD_NOT_ALLOWED: (
        "Method not allowed",
        "This address does not accept this kind of request.",
    ),
    status.HTTP_422_UNPROCESSABLE_CONTENT: (
        "Invalid request",
        "The request contains values the board cannot use.",
    ),
}
_GENERIC_PAGE = ("Something went wrong", "The request could not be completed.")


def _is_api(request: Request) -> bool:
    return request.url.path.startswith("/api/")


def error_page(request: Request, status_code: int) -> HTMLResponse:
    title, message = _PAGES.get(status_code, _GENERIC_PAGE)
    return templates.TemplateResponse(
        request,
        "error.html",
        {"status_code": status_code, "title": title, "message": message},
        status_code=status_code,
    )


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(LoginRequiredError)
    async def login_required(request: Request, _exc: LoginRequiredError):
        """Pages need a signed-in user: send others to the login page."""
        target = request.app.url_path_for("login")
        if request.method == "GET":
            target += "?" + urlencode({"next": request.url.path})
        return RedirectResponse(target, status_code=status.HTTP_303_SEE_OTHER)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException):
        if _is_api(request):
            return await http_exception_handler(request, exc)
        return error_page(request, exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        if _is_api(request):
            return await request_validation_exception_handler(request, exc)
        # Pages only validate ids in the path: a malformed id finds nothing.
        return error_page(request, status.HTTP_404_NOT_FOUND)

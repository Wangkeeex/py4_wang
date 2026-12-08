"""API documentation page at /docs, with a way back to the boards."""

from fastapi import APIRouter, Request
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse

router = APIRouter(include_in_schema=False)

_SWAGGER_PARAMETERS = {
    "docExpansion": "list",
    "defaultModelsExpandDepth": 0,
    "displayRequestDuration": True,
    "tryItOutEnabled": True,
}

_BAR = """
<header class="docs-bar">
  <a class="docs-bar__back" href="{boards}">
    <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M10 3.5 5.5 8l4.5 4.5"
      fill="none" stroke="currentColor" stroke-width="1.8"
      stroke-linecap="round" stroke-linejoin="round"/></svg>
    Back to the boards
  </a>
  <span class="docs-bar__title">Kanban · API documentation</span>
</header>
"""


@router.get("/docs", response_class=HTMLResponse, name="swagger_ui_html")
def swagger_ui(request: Request) -> HTMLResponse:
    """Swagger UI with the site's top bar above it."""
    url = request.app.url_path_for
    page = get_swagger_ui_html(
        openapi_url=request.app.openapi_url,
        title="API documentation · Kanban",
        swagger_favicon_url=str(url("static", path="/img/favicon.svg")),
        swagger_ui_parameters=_SWAGGER_PARAMETERS,
    )
    stylesheet = url("static", path="/css/docs.css")
    html = page.body.decode()
    html = html.replace(
        "</head>", f'<link rel="stylesheet" href="{stylesheet}">\n</head>'
    )
    html = html.replace(
        "<body>", "<body>" + _BAR.format(boards=url("boards")), 1
    )
    return HTMLResponse(html)

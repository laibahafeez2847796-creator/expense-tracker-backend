from pathlib import Path

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

STATIC_DIR = Path(__file__).parent / "static"
DOCS_HTML = STATIC_DIR / "docs.html"

PUBLIC_PATHS = {"/signup", "/login", "/docs", "/openapi.json", "/static"}


def configure_docs(app: FastAPI) -> None:
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/docs", include_in_schema=False)
    def custom_swagger_ui() -> HTMLResponse:
        return HTMLResponse(DOCS_HTML.read_text(encoding="utf-8"))

    def custom_openapi() -> dict:
        if app.openapi_schema:
            return app.openapi_schema

        openapi_schema = get_openapi(
            title=app.title,
            version=app.version,
            description=app.description,
            routes=app.routes,
        )

        openapi_schema.setdefault("components", {})["securitySchemes"] = {
            "BearerAuth": {
                "type": "http",
                "scheme": "bearer",
                "bearerFormat": "JWT",
                "description": "JWT from POST /login",
            }
        }

        for path, path_item in openapi_schema.get("paths", {}).items():
            if path in ("/signup", "/login"):
                continue

            for method, operation in path_item.items():
                if method in ("get", "post", "put", "delete", "patch") and isinstance(
                    operation, dict
                ):
                    operation["security"] = [{"BearerAuth": []}]

        app.openapi_schema = openapi_schema
        return app.openapi_schema

    app.openapi = custom_openapi  # type: ignore[method-assign]

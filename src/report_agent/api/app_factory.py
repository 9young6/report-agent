"""FastAPI application factory for the report agent service."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse
from starlette.routing import Match

from report_agent.core.template_compiler import TemplateCompiler
from report_agent.core.workbench_store import WorkbenchStore


def resolve_frontend_dist(frontend_dist: Path | None = None) -> Path:
    if frontend_dist is not None:
        return Path(frontend_dist)
    return Path(__file__).resolve().parents[3] / "frontend" / "dist"


def _matches_existing_route(app: FastAPI, scope: dict) -> bool:
    return any(route.matches(scope)[0] == Match.FULL for route in app.router.routes)


def _resolve_static_file(dist_dir: Path, request_path: str) -> Path | None:
    relpath = request_path.lstrip("/") or "index.html"
    candidate = (dist_dir / relpath).resolve()
    dist_root = dist_dir.resolve()
    try:
        candidate.relative_to(dist_root)
    except ValueError:
        return None
    if candidate.is_file():
        return candidate
    return None


def _is_html_navigation_request(request: Request) -> bool:
    accept = request.headers.get("accept", "")
    return "text/html" in accept or "*/*" in accept


def _should_serve_spa_index(request: Request) -> bool:
    path = request.url.path
    if path.startswith(("/api/", "/runs", "/templates", "/fillers", "/download", "/health")):
        return False
    if Path(path).suffix:
        return False
    return _is_html_navigation_request(request)


def register_frontend(app: FastAPI, dist_dir: Path) -> None:
    index_file = dist_dir / "index.html"
    if not dist_dir.exists() or not index_file.exists():
        return

    @app.middleware("http")
    async def serve_frontend(request: Request, call_next):
        if request.method not in {"GET", "HEAD"}:
            return await call_next(request)

        if _matches_existing_route(request.app, request.scope):
            return await call_next(request)

        target = _resolve_static_file(dist_dir, request.url.path)
        if target is not None:
            return FileResponse(target)

        if _should_serve_spa_index(request):
            return FileResponse(index_file)

        return await call_next(request)


def create_app(
    *,
    workbench: WorkbenchStore | None = None,
    compiler: TemplateCompiler | None = None,
    frontend_dist: Path | None = None,
) -> FastAPI:
    app = FastAPI(title="Report Agent API", version="0.5.0")
    app.state.workbench = workbench or WorkbenchStore()
    app.state.compiler = compiler or TemplateCompiler()

    from report_agent.api.server import register_routes

    register_routes(app)
    register_frontend(app, resolve_frontend_dist(frontend_dist))

    return app

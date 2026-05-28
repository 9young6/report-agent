"""FastAPI application factory for the report agent service."""
from __future__ import annotations

from fastapi import FastAPI

from report_agent.core.template_compiler import TemplateCompiler
from report_agent.core.workbench_store import WorkbenchStore


def create_app(
    *,
    workbench: WorkbenchStore | None = None,
    compiler: TemplateCompiler | None = None,
) -> FastAPI:
    app = FastAPI(title="Report Agent API", version="0.5.0")
    app.state.workbench = workbench or WorkbenchStore()
    app.state.compiler = compiler or TemplateCompiler()

    from report_agent.api.server import register_routes

    register_routes(app)
    return app

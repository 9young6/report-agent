"""Dependency providers shared between FastAPI routes and service helpers."""
from __future__ import annotations

from fastapi import Request

from report_agent.core.template_compiler import TemplateCompiler
from report_agent.core.workbench_store import WorkbenchStore

_workbench_instance: WorkbenchStore | None = None
_compiler_instance: TemplateCompiler | None = None


def _get_default_workbench() -> WorkbenchStore:
    global _workbench_instance
    if _workbench_instance is None:
        _workbench_instance = WorkbenchStore()
    return _workbench_instance


def _get_default_compiler() -> TemplateCompiler:
    global _compiler_instance
    if _compiler_instance is None:
        _compiler_instance = TemplateCompiler()
    return _compiler_instance


def get_workbench(request: Request = None) -> WorkbenchStore:
    if request is not None:
        return request.app.state.workbench
    return _get_default_workbench()


def get_compiler(request: Request = None) -> TemplateCompiler:
    if request is not None:
        return request.app.state.compiler
    return _get_default_compiler()

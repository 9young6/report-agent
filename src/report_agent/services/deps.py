"""Dependency injection singletons shared between server.py and services."""
from __future__ import annotations

from report_agent.core.template_compiler import TemplateCompiler
from report_agent.core.workbench_store import WorkbenchStore

_workbench_instance: WorkbenchStore | None = None
_compiler_instance: TemplateCompiler | None = None


def get_workbench() -> WorkbenchStore:
    global _workbench_instance
    if _workbench_instance is None:
        _workbench_instance = WorkbenchStore()
    return _workbench_instance


def get_compiler() -> TemplateCompiler:
    global _compiler_instance
    if _compiler_instance is None:
        _compiler_instance = TemplateCompiler()
    return _compiler_instance

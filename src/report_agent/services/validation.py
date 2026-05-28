"""Validation logic for templates, fillings, and profiles."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from report_agent.core.parser import TemplateParser
from report_agent.core.security import validate_relative_workspace_path
from report_agent.core.template_compiler import TemplateCompiler
from report_agent.core.workbench_store import WorkbenchStore
from report_agent.exceptions import ReportGenerationError
from report_agent.fillers.registry import FillerRegistry

from .config_service import (
    GENERATOR_PROFILE_KEYS,
    SENSITIVE_INLINE_KEYS,
)
from .deps import get_compiler, get_workbench


def merge_compiled_fillings(
    markdown_source: str,
    fillings: dict[str, dict[str, Any]],
    compiler: TemplateCompiler | None = None,
) -> dict[str, dict[str, Any]]:
    if compiler is None:
        compiler = get_compiler()
    result = compiler.compile_or_raise(markdown_source, explicit_fillings=fillings)
    effective = {
        name: dict(config)
        for name, config in result.compiled_fillings.items()
    }
    for name, config in fillings.items():
        effective[name] = dict(config)
    return effective


def validate_runtime_fillings(
    workspace_dir: Path,
    fillings: dict[str, dict[str, Any]],
) -> None:
    def _walk(value: Any, field_name: str | None = None) -> None:
        if isinstance(value, dict):
            for key, inner in value.items():
                if key in SENSITIVE_INLINE_KEYS:
                    raise ReportGenerationError(
                        f"Field '{key}' must be supplied through a profile."
                    )
                if key == "source" and isinstance(inner, str):
                    if inner.startswith("file://"):
                        raise ReportGenerationError(
                            "Local file URIs are not allowed in workbench requests."
                        )
                    if "://" not in inner:
                        validate_relative_workspace_path(
                            inner,
                            workspace_dir,
                            label="Template source path",
                        )
                _walk(inner, key)
            return
        if isinstance(value, list):
            for inner in value:
                _walk(inner, field_name)

    _walk(fillings)


def validate_template_payload(
    payload: Any,
    compiler: TemplateCompiler | None = None,
    workbench: WorkbenchStore | None = None,
) -> None:
    if workbench is None:
        workbench = get_workbench()
    effective = merge_compiled_fillings(payload.markdown_source, payload.fillings, compiler=compiler)
    validate_runtime_fillings(workbench.workspace_dir, effective)


def validate_run_fillings_ready(
    markdown_source: str,
    fillings: dict[str, dict[str, Any]],
    compiler: TemplateCompiler | None = None,
) -> None:
    effective = merge_compiled_fillings(markdown_source, fillings, compiler=compiler)
    placeholders = TemplateParser(markdown_source).parse()
    placeholder_names = {item.node_id for item in placeholders}

    unconfigured = sorted(
        name for name in placeholder_names
        if not effective.get(name, {}).get("type")
    )
    if unconfigured:
        available = ", ".join(FillerRegistry.list())
        raise ReportGenerationError(
            "The following placeholders are missing a filler type: "
            f"{', '.join(unconfigured)}. "
            f"Available types: {available}."
        )


def validate_profile_config(
    profile_type: str,
    config: dict[str, Any],
    workbench: WorkbenchStore | None = None,
) -> dict[str, Any]:
    if workbench is None:
        workbench = get_workbench()
    if profile_type not in GENERATOR_PROFILE_KEYS:
        raise ReportGenerationError(
            "Unsupported profile type. Use one of: llm, ragflow, db, output."
        )
    unknown = sorted(set(config) - GENERATOR_PROFILE_KEYS[profile_type])
    if unknown:
        raise ReportGenerationError(
            f"Unsupported keys for profile type '{profile_type}': {', '.join(unknown)}"
        )

    normalized = dict(config)
    if profile_type == "output" and "output_dir" in normalized:
        validate_relative_workspace_path(
            normalized["output_dir"],
            workbench.workspace_dir,
            label="Output directory",
        )
    if profile_type == "db" and "connection_string" in normalized:
        if not isinstance(normalized["connection_string"], str) or not normalized["connection_string"].strip():
            raise ReportGenerationError("db profile requires a non-empty connection_string.")
    return normalized

"""Validation logic for templates, fillings, and profiles."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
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


@dataclass(frozen=True)
class SuggestionItem:
    id: str
    name: str
    type: str
    reason: str
    excerpt: str
    start: int
    end: int
    location: dict[str, int]
    config: dict[str, Any]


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


def build_validation_result(
    *,
    mode: str,
    template: dict[str, Any],
    workbench: WorkbenchStore,
    compiler: TemplateCompiler,
) -> dict[str, Any]:
    settings = workbench.get_settings()
    compile_result = compiler.compile(
        template.get("markdown_source", ""),
        explicit_fillings=template.get("fillings", {}),
    )
    effective_fillings = {
        name: dict(config)
        for name, config in compile_result.compiled_fillings.items()
    }
    for name, config in (template.get("fillings") or {}).items():
        effective_fillings[name] = dict(config)

    checks: list[dict[str, Any]] = []
    for diagnostic in compile_result.diagnostics:
        checks.append(
            {
                "level": diagnostic.level,
                "code": diagnostic.code,
                "message": diagnostic.message,
                "name": diagnostic.name,
                "location": diagnostic.location,
                "scope": "compile",
            }
        )

    placeholders = TemplateParser(compile_result.compiled_template).parse()
    placeholder_names = {item.node_id for item in placeholders}
    bindings = compile_result.bindings

    for name in sorted(placeholder_names):
        config = effective_fillings.get(name, {})
        if config.get("type"):
            continue
        checks.append(
            {
                "level": "error",
                "code": "missing-filler-type",
                "message": f"占位符 '{name}' 缺少 filler type。",
                "name": name,
                "location": (bindings.get(name) or {}).get("placeholder"),
                "scope": "fillings",
            }
        )

    mock_mode = bool(settings.get("mock_mode"))
    output_dir = (settings.get("output") or {}).get("output_dir")
    if mode == "generate" and not output_dir:
        checks.append(
            {
                "level": "error",
                "code": "missing-output-dir",
                "message": "生成 DOCX 前需要先设置输出目录。",
                "scope": "settings",
            }
        )

    used_types = {config.get("type") for config in effective_fillings.values() if config.get("type")}
    summary = {
        "mode": mode,
        "mock_mode": mock_mode,
        "output_dir_required": mode == "generate",
        "output_dir_configured": bool(output_dir),
        "fillers_used": sorted(used_types),
        "checks": {
            "error": sum(1 for item in checks if item["level"] == "error"),
            "warning": sum(1 for item in checks if item["level"] == "warning"),
        },
    }
    return {
        "ok": not any(item["level"] == "error" for item in checks),
        "compiled_template": compile_result.compiled_template,
        "compiled_fillings": effective_fillings,
        "bindings": bindings,
        "diagnostics": [item.to_dict() for item in compile_result.diagnostics],
        "checks": checks,
        "summary": summary,
    }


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

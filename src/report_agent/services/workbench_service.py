"""Workbench-oriented validation and suggestion helpers."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from typing import Any

from report_agent.core.analyzer import TemplateAnalyzer
from report_agent.core.parser import TemplateParser
from report_agent.core.template_compiler import TemplateCompiler
from report_agent.core.workbench_store import WorkbenchStore

from .config_service import build_generator_kwargs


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


async def build_suggestions(
    *,
    template: str,
    config: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    kwargs = build_generator_kwargs(
        json.dumps(config or {}, sort_keys=True, default=str)
    )
    analyzer = TemplateAnalyzer(
        llm_endpoint=kwargs.get("llm_endpoint", "http://localhost:8000/v1"),
        llm_api_key=kwargs.get("llm_api_key", "sk-no-key"),
        llm_model=kwargs.get("llm_model"),
        mock_mode=kwargs.get("mock_mode", False),
    )
    analysis = await analyzer.analyze(template)
    analyzed_fillings = analysis.get("fillings", {})
    if not analyzed_fillings:
        return _fallback_suggestions(template)
    suggestions: list[dict[str, Any]] = []
    current_index = 0

    for name, config_item in analyzed_fillings.items():
        placeholder = f"{{% {name} %}}"
        placeholder_index = analysis["template"].find(placeholder, current_index)
        if placeholder_index < 0:
            placeholder_index = analysis["template"].find(placeholder)
        if placeholder_index < 0:
            continue
        excerpt, start, end = _locate_original_excerpt(
            template,
            analysis["template"],
            placeholder,
            placeholder_index,
        )
        suggestions.append(
            asdict(
                SuggestionItem(
                    id=f"{name}:{start}:{end}",
                    name=name,
                    type=config_item.get("type", "llm"),
                    reason=config_item.get("reason", ""),
                    excerpt=excerpt,
                    start=start,
                    end=end,
                    location=_offset_to_location(template, start, end),
                    config=config_item,
                )
            )
        )
        current_index = placeholder_index + len(placeholder)
    return suggestions


def _fallback_suggestions(template: str) -> list[dict[str, Any]]:
    suggestions: list[dict[str, Any]] = []
    lines = template.splitlines(keepends=True)
    offset = 0
    counter = 0

    for raw_line in lines:
        line = raw_line.rstrip("\r\n")
        stripped = line.strip()
        start = offset
        end = offset + len(line)
        offset += len(raw_line)
        if not _looks_like_suggestion_candidate(stripped):
            continue
        name = f"auto_para_{counter}"
        counter += 1
        config = {
            "type": "llm",
            "prompt": f"请基于上下文撰写以下内容：{stripped[:100]}",
            "reason": "检测到较长正文段落，适合转成占位符后再配置生成方式。",
        }
        suggestions.append(
            asdict(
                SuggestionItem(
                    id=f"{name}:{start}:{end}",
                    name=name,
                    type="llm",
                    reason=config["reason"],
                    excerpt=stripped,
                    start=start,
                    end=end,
                    location=_offset_to_location(template, start, end),
                    config=config,
                )
            )
        )
    return suggestions


def _looks_like_suggestion_candidate(text: str) -> bool:
    if len(text) < 40:
        return False
    if text.startswith(("#", "-", "*", "|")):
        return False
    if text[:2].isdigit() and text[2:3] == ".":
        return False
    return True


def _locate_original_excerpt(
    original: str,
    analyzed: str,
    placeholder: str,
    placeholder_index: int,
) -> tuple[str, int, int]:
    prefix = analyzed[:placeholder_index]
    suffix = analyzed[placeholder_index + len(placeholder) :]
    start = len(prefix)
    end = len(original) - len(suffix)
    excerpt = original[start:end].strip()
    return excerpt, start, end


def _offset_to_location(text: str, start: int, end: int) -> dict[str, int]:
    line = text.count("\n", 0, start) + 1
    line_start = text.rfind("\n", 0, start)
    if line_start == -1:
        line_start = -1
    end_line = text.count("\n", 0, end) + 1
    end_line_start = text.rfind("\n", 0, end)
    if end_line_start == -1:
        end_line_start = -1
    return {
        "line": line,
        "column": start - line_start,
        "offset": start,
        "end_line": end_line,
        "end_column": end - end_line_start,
        "end_offset": end,
    }

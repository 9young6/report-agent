"""Template compilation, analysis, and file decoding."""
from __future__ import annotations

import json
from typing import Any

from report_agent.core.analyzer import TemplateAnalyzer
from report_agent.core.template_compiler import TemplateCompiler
from report_agent.exceptions import ReportGenerationError

from .config_service import build_generator_kwargs, get_generator
from .deps import get_compiler


def compile_template_response(
    req_template: str,
    req_config: dict[str, Any] | None = None,
    compiler: TemplateCompiler | None = None,
) -> dict[str, Any]:
    if compiler is None:
        compiler = get_compiler()
    get_generator(req_config)
    result = compiler.compile(req_template)
    return {
        "compiled_template": result.compiled_template,
        "compiled_fillings": result.compiled_fillings,
        "bindings": result.bindings,
        "diagnostics": [item.to_dict() for item in result.diagnostics],
    }


async def analyze_template_response(
    req_template: str,
    req_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    kwargs = build_generator_kwargs(
        json.dumps(req_config or {}, sort_keys=True, default=str)
    )
    analyzer = TemplateAnalyzer(
        llm_endpoint=kwargs.get("llm_endpoint", "http://localhost:8000/v1"),
        llm_api_key=kwargs.get("llm_api_key", "sk-no-key"),
        llm_model=kwargs.get("llm_model"),
        mock_mode=kwargs.get("mock_mode", False),
    )
    result = await analyzer.analyze(req_template)
    return {"template": result["template"], "fillings": result["fillings"]}


def decode_markdown_upload(content: bytes) -> str:
    """Decode uploaded markdown bytes, supporting UTF-8, UTF-8-BOM, and GB18030."""
    if content.startswith(b"\xef\xbb\xbf"):
        return content.decode("utf-8-sig")
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError:
        pass
    try:
        return content.decode("gb18030")
    except UnicodeDecodeError:
        pass

    raise ReportGenerationError(
        "Unsupported markdown encoding. Use UTF-8, UTF-8 with BOM, or GB18030."
    )


def summarize_run(run: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": run["id"],
        "template_id": run["template_id"],
        "template_name": (run.get("template_snapshot") or {}).get("name"),
        "mode": run["mode"],
        "status": run["status"],
        "output_relpath": run["output_relpath"],
        "error_summary": run["error_summary"],
        "started_at": run["started_at"],
        "finished_at": run["finished_at"],
    }

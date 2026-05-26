"""FastAPI service for report generation."""
from __future__ import annotations

import json
import os
from functools import lru_cache
from typing import Any, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from report_agent.batch import BatchGenerator
from report_agent.core.analyzer import TemplateAnalyzer
from report_agent.core.security import validate_output_path
from report_agent.core.template_compiler import TemplateCompiler
from report_agent.core.template_store import TemplateStore
from report_agent.exceptions import ReportGenerationError
from report_agent.fillers.registry import FillerRegistry
from report_agent.generator import ReportGenerator

app = FastAPI(title="Report Agent API", version="0.4.0")

store = TemplateStore()


class GenerateRequest(BaseModel):
    template: str = Field(..., description="Markdown template text")
    fillings: dict[str, dict[str, Any]] = Field(default_factory=dict)
    output_path: Optional[str] = Field(
        default=None, description="Path for the output DOCX (optional when dry_run=True)"
    )
    config: Optional[dict[str, Any]] = Field(
        default=None, description="Generator configuration overrides"
    )
    dry_run: bool = False


class GenerateResponse(BaseModel):
    rendered: str
    output_path: str
    dry_run: bool


class BatchRequest(BaseModel):
    template: str = Field(..., description="Markdown template text")
    fillings: dict[str, dict[str, Any]] = Field(default_factory=dict)
    params: dict[str, list[Any]] = Field(..., description="Parameter matrix")
    output_pattern: str = Field(..., description="Output path pattern with Jinja2 vars")
    output_dir: Optional[str] = Field(default=None)
    config: Optional[dict[str, Any]] = Field(default=None)


class BatchResponse(BaseModel):
    outputs: list[str]


class HealthResponse(BaseModel):
    status: str
    fillers: list[str]


class AnalyzeRequest(BaseModel):
    template: str = Field(..., description="Raw Markdown text without placeholders")
    config: Optional[dict[str, Any]] = Field(default=None, description="Generator config overrides")


class AnalyzeResponse(BaseModel):
    template: str
    fillings: dict[str, dict[str, Any]]


class CompileTemplateRequest(BaseModel):
    template: str = Field(..., description="Raw Markdown template text")
    config: Optional[dict[str, Any]] = Field(default=None, description="Reserved for future use")


class CompileTemplateResponse(BaseModel):
    compiled_template: str
    compiled_fillings: dict[str, dict[str, Any]]
    bindings: dict[str, Any]
    diagnostics: list[dict[str, Any]]


class SaveTemplateRequest(BaseModel):
    template: str
    fillings: dict[str, dict[str, Any]]
    name: Optional[str] = None


class TemplateListItem(BaseModel):
    filename: str
    title: str
    saved_at: str
    placeholder_count: int


class TemplateListResponse(BaseModel):
    templates: list[TemplateListItem]


@lru_cache(maxsize=32)
def _build_generator_kwargs(config_json: str) -> dict[str, Any]:
    """Build and cache immutable generator kwargs from config + env defaults.

    Priority: config (from API request) > env vars > defaults.
    """
    config = json.loads(config_json) if config_json else {}
    kwargs: dict[str, Any] = {}

    # Env vars provide defaults, config from API request overrides them
    env_map = {
        "ragflow_endpoint": "RAGFLOW_ENDPOINT",
        "ragflow_api_key": "RAGFLOW_API_KEY",
        "ragflow_api_path": "RAGFLOW_API_PATH",
        "llm_endpoint": "LLM_ENDPOINT",
        "llm_api_key": "LLM_API_KEY",
        "llm_model": "LLM_MODEL",
        "image_endpoint": "IMAGE_ENDPOINT",
        "mock_mode": "MOCK_MODE",
        "dry_run": "DRY_RUN",
        "font_name": "FONT_NAME",
    }
    for key, env_var in env_map.items():
        val = os.environ.get(env_var)
        if val is not None:
            if key in ("mock_mode", "dry_run"):
                kwargs[key] = val.lower() in ("1", "true", "yes")
            else:
                kwargs[key] = val

    # Config from API request takes highest priority
    if config:
        kwargs.update(config)

    return kwargs


def _get_generator(config: dict[str, Any] | None = None) -> ReportGenerator:
    """Build a fresh ReportGenerator from config + env defaults."""
    kwargs = _build_generator_kwargs(json.dumps(config, sort_keys=True, default=str))
    return ReportGenerator(**kwargs)


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok", fillers=FillerRegistry.list())


@app.get("/fillers")
async def list_fillers() -> dict[str, list[str]]:
    return {"fillers": FillerRegistry.list()}


@app.post("/generate", response_model=GenerateResponse)
async def generate(req: GenerateRequest) -> GenerateResponse:
    output_path = req.output_path or "report.docx"
    if not req.dry_run:
        validate_output_path(output_path)
    gen = _get_generator(req.config)
    gen.dry_run = req.dry_run
    try:
        rendered = await gen.generate(
            template=req.template,
            output=output_path,
            fillings=req.fillings,
        )
        return GenerateResponse(
            rendered=rendered,
            output_path=output_path,
            dry_run=req.dry_run,
        )
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        import logging
        logging.getLogger("report_agent").exception("Unexpected error in /generate")
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@app.post("/batch", response_model=BatchResponse)
async def batch(req: BatchRequest) -> BatchResponse:
    gen = _get_generator(req.config)
    batch_gen = BatchGenerator(gen)
    try:
        outputs = await batch_gen.run(
            template=req.template,
            fillings=req.fillings,
            params=req.params,
            output_pattern=req.output_pattern,
            output_dir=req.output_dir,
        )
        return BatchResponse(outputs=[str(p) for p in outputs])
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        import logging
        logging.getLogger("report_agent").exception("Unexpected error in /batch")
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@app.post("/compile-template", response_model=CompileTemplateResponse)
async def compile_template(req: CompileTemplateRequest) -> CompileTemplateResponse:
    _get_generator(req.config)
    compiler = TemplateCompiler()
    result = compiler.compile(req.template)
    return CompileTemplateResponse(
        compiled_template=result.compiled_template,
        compiled_fillings=result.compiled_fillings,
        bindings=result.bindings,
        diagnostics=[item.to_dict() for item in result.diagnostics],
    )


@app.post("/analyze-template", response_model=AnalyzeResponse)
async def analyze_template(req: AnalyzeRequest) -> AnalyzeResponse:
    """Analyze a raw Markdown template and auto-generate placeholders + fillings."""
    kwargs = _build_generator_kwargs(
        json.dumps(req.config or {}, sort_keys=True, default=str)
    )
    analyzer = TemplateAnalyzer(
        llm_endpoint=kwargs.get("llm_endpoint", "http://localhost:8000/v1"),
        llm_api_key=kwargs.get("llm_api_key", "sk-no-key"),
        llm_model=kwargs.get("llm_model"),
        mock_mode=kwargs.get("mock_mode", False),
    )
    try:
        result = await analyzer.analyze(req.template)
        return AnalyzeResponse(
            template=result["template"],
            fillings=result["fillings"],
        )
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        import logging
        logging.getLogger("report_agent").exception("Unexpected error in /analyze-template")
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@app.post("/import-template", response_model=AnalyzeResponse)
async def import_template(
    file: UploadFile = File(..., description="Markdown template file (.md)"),
    auto_analyze: bool = Form(default=True, description="Whether to auto-analyze and insert placeholders"),
    config: Optional[str] = Form(default=None, description="JSON-encoded generator config overrides"),
) -> AnalyzeResponse:
    """Import a Markdown file, optionally auto-analyze to generate placeholders."""
    content = await file.read()
    markdown_text = content.decode("utf-8")

    if not auto_analyze:
        return AnalyzeResponse(template=markdown_text, fillings={})

    cfg = json.loads(config) if config else {}
    kwargs = _build_generator_kwargs(json.dumps(cfg, sort_keys=True, default=str))
    analyzer = TemplateAnalyzer(
        llm_endpoint=kwargs.get("llm_endpoint", "http://localhost:8000/v1"),
        llm_api_key=kwargs.get("llm_api_key", "sk-no-key"),
        llm_model=kwargs.get("llm_model"),
        mock_mode=kwargs.get("mock_mode", False),
    )
    try:
        result = await analyzer.analyze(markdown_text)
        return AnalyzeResponse(
            template=result["template"],
            fillings=result["fillings"],
        )
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        import logging
        logging.getLogger("report_agent").exception("Unexpected error in /import-template")
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@app.get("/templates", response_model=TemplateListResponse)
async def list_templates() -> TemplateListResponse:
    """List all saved templates."""
    items = store.list_templates()
    return TemplateListResponse(
        templates=[TemplateListItem(**item) for item in items]
    )


@app.post("/templates/save")
async def save_template(req: SaveTemplateRequest) -> dict[str, str]:
    """Save a template with its fillings configuration."""
    try:
        filepath = store.save(req.template, req.fillings, name=req.name)
        return {"filename": filepath.name, "status": "saved"}
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        import logging
        logging.getLogger("report_agent").exception("Unexpected error in /templates/save")
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@app.get("/templates/{filename}")
async def load_template(filename: str) -> dict[str, Any]:
    """Load a saved template by filename."""
    filepath = store.store_dir / filename
    if not filepath.exists():
        raise HTTPException(status_code=404, detail=f"妯℃澘鏂囦欢涓嶅瓨鍦? {filepath}")
    try:
        return store.load(filename)
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/templates/{filename}")
async def delete_template(filename: str) -> dict[str, str]:
    """Delete a saved template."""
    store.delete(filename)
    return {"filename": filename, "status": "deleted"}


def main() -> None:
    import uvicorn

    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()

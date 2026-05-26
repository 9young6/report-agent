"""FastAPI service for report generation and the single-user workbench."""
from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from jinja2 import StrictUndefined
from jinja2.exceptions import UndefinedError
from jinja2.sandbox import SandboxedEnvironment
from pydantic import BaseModel, ConfigDict, Field, model_validator

from report_agent.batch import BatchGenerator
from report_agent.core.analyzer import TemplateAnalyzer
from report_agent.core.security import (
    validate_output_path,
    validate_relative_workspace_path,
)
from report_agent.core.template_compiler import TemplateCompiler
from report_agent.core.template_store import TemplateStore, _sanitize_filename
from report_agent.core.workbench_store import WorkbenchStore
from report_agent.exceptions import ReportGenerationError
from report_agent.fillers.registry import FillerRegistry
from report_agent.generator import ReportGenerator

LOGGER = logging.getLogger("report_agent")
app = FastAPI(title="Report Agent API", version="0.5.0")

store = TemplateStore()
workbench = WorkbenchStore()
compiler = TemplateCompiler()
template_render_env = SandboxedEnvironment(
    undefined=StrictUndefined,
    block_start_string="[%", block_end_string="%]",
)
value_render_env = SandboxedEnvironment(undefined=StrictUndefined)

GENERATOR_PROFILE_KEYS = {
    "llm": {"llm_endpoint", "llm_api_key", "llm_model", "mock_mode"},
    "ragflow": {"ragflow_endpoint", "ragflow_api_key", "ragflow_api_path"},
    "db": {"connection_string"},
    "output": {"output_dir", "font_name"},
}
SENSITIVE_INLINE_KEYS = {
    "connection_string",
    "llm_endpoint",
    "llm_api_key",
    "llm_model",
    "ragflow_endpoint",
    "ragflow_api_key",
    "ragflow_api_path",
    "image_endpoint",
    "output_dir",
    "output_path",
}


class GenerateRequest(BaseModel):
    template: str = Field(..., description="Markdown template text")
    fillings: dict[str, dict[str, Any]] = Field(default_factory=dict)
    output_path: Optional[str] = Field(
        default=None,
        description="Path for the output DOCX (optional when dry_run=True)",
    )
    config: Optional[dict[str, Any]] = Field(
        default=None,
        description="Generator configuration overrides",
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
    config: Optional[dict[str, Any]] = Field(
        default=None,
        description="Generator config overrides",
    )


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


class TemplateResourcePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    markdown_source: str
    fillings: dict[str, dict[str, Any]] = Field(default_factory=dict)
    example_params: dict[str, Any] = Field(default_factory=dict)
    note: str | None = None


class ProfilePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    type: str
    config: dict[str, Any] = Field(default_factory=dict)


class RunTemplateDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = "Draft Template"
    markdown_source: str
    fillings: dict[str, dict[str, Any]] = Field(default_factory=dict)
    example_params: dict[str, Any] = Field(default_factory=dict)
    note: str | None = None


class RunCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: str
    template_id: int | None = None
    template: RunTemplateDraft | None = None
    profile_ids: list[int] = Field(default_factory=list)
    input_params: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_mode_and_template(self) -> "RunCreateRequest":
        if self.mode not in {"dry_run", "generate"}:
            raise ValueError("mode must be dry_run or generate")
        if self.template_id is None and self.template is None:
            raise ValueError("template_id or template is required")
        if self.template_id is not None and self.template is not None:
            raise ValueError("template_id and template cannot both be provided")
        if self.mode == "generate" and self.template is not None:
            raise ValueError("generate mode requires a saved template_id")
        return self


@lru_cache(maxsize=32)
def _build_generator_kwargs(config_json: str) -> dict[str, Any]:
    """Build and cache immutable generator kwargs from config + env defaults."""
    config = json.loads(config_json) if config_json else {}
    kwargs: dict[str, Any] = {}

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

    if config:
        kwargs.update(config)

    return kwargs


def _get_generator(config: dict[str, Any] | None = None) -> ReportGenerator:
    """Build a fresh ReportGenerator from config + env defaults."""
    kwargs = _build_generator_kwargs(json.dumps(config or {}, sort_keys=True, default=str))
    return ReportGenerator(**kwargs)


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def _append_step(step_logs: list[dict[str, Any]], step: str, message: str) -> None:
    step_logs.append({"step": step, "message": message, "at": _utcnow()})


def _coerce_not_found(exc: ReportGenerationError) -> HTTPException:
    return HTTPException(status_code=404, detail=str(exc))


def _merge_compiled_fillings(
    markdown_source: str,
    fillings: dict[str, dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    result = compiler.compile_or_raise(markdown_source, explicit_fillings=fillings)
    effective = {
        name: dict(config)
        for name, config in result.compiled_fillings.items()
    }
    for name, config in fillings.items():
        effective[name] = dict(config)
    return effective


def _validate_runtime_fillings(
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


def _validate_template_payload(payload: TemplateResourcePayload | RunTemplateDraft) -> None:
    effective = _merge_compiled_fillings(payload.markdown_source, payload.fillings)
    _validate_runtime_fillings(workbench.workspace_dir, effective)


def _validate_profile_config(profile_type: str, config: dict[str, Any]) -> dict[str, Any]:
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


def _render_value(value: Any, params: dict[str, Any]) -> Any:
    if isinstance(value, str):
        return value_render_env.from_string(value).render(params)
    if isinstance(value, dict):
        return {key: _render_value(inner, params) for key, inner in value.items()}
    if isinstance(value, list):
        return [_render_value(inner, params) for inner in value]
    return value


def _render_single_run_inputs(
    markdown_source: str,
    fillings: dict[str, dict[str, Any]],
    params: dict[str, Any],
) -> tuple[str, dict[str, dict[str, Any]]]:
    try:
        rendered_template = template_render_env.from_string(markdown_source).render(params)
        rendered_fillings = {
            name: {
                key: _render_value(value, params)
                for key, value in config.items()
            }
            for name, config in fillings.items()
        }
        return rendered_template, rendered_fillings
    except UndefinedError as exc:
        raise ReportGenerationError(f"Missing input parameter for run rendering: {exc}") from exc


def _resolve_profiles(profile_ids: list[int]) -> list[dict[str, Any]]:
    profiles: list[dict[str, Any]] = []
    for profile_id in profile_ids:
        try:
            profiles.append(workbench.get_profile(profile_id))
        except ReportGenerationError as exc:
            raise ReportGenerationError(f"Profile {profile_id} not found.") from exc
    return profiles


def _collect_generator_config(
    profiles: list[dict[str, Any]],
) -> tuple[dict[str, Any], str | None]:
    generator_config: dict[str, Any] = {}
    output_dir: str | None = None
    for profile in profiles:
        config = dict(profile["config"])
        if profile["type"] == "output":
            if "font_name" in config:
                generator_config["font_name"] = config["font_name"]
            if "output_dir" in config:
                output_dir = str(config["output_dir"])
            continue
        if profile["type"] == "db":
            continue
        generator_config.update(config)
    return generator_config, output_dir


def _build_output_path(
    *,
    mode: str,
    output_dir: str | None,
    template_name: str,
    run_id: int,
) -> tuple[Path, str | None]:
    filename = f"{_sanitize_filename(template_name) or 'report'}_{run_id}.docx"
    if mode == "dry_run":
        scratch = workbench.workspace_dir / "reports" / "_dry_run"
        scratch.mkdir(parents=True, exist_ok=True)
        return scratch / filename, None

    if not output_dir:
        raise ReportGenerationError(
            "Generate mode requires an output profile with a relative output_dir."
        )

    resolved_dir = validate_relative_workspace_path(
        output_dir,
        workbench.workspace_dir,
        label="Output directory",
    )
    resolved_dir.mkdir(parents=True, exist_ok=True)
    relpath = (Path(output_dir) / filename).as_posix()
    return resolved_dir / filename, relpath


def _summarize_run(run: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": run["id"],
        "template_id": run["template_id"],
        "mode": run["mode"],
        "status": run["status"],
        "output_relpath": run["output_relpath"],
        "error_summary": run["error_summary"],
        "started_at": run["started_at"],
        "finished_at": run["finished_at"],
    }


def _compile_template_response(req: CompileTemplateRequest) -> CompileTemplateResponse:
    _get_generator(req.config)
    result = compiler.compile(req.template)
    return CompileTemplateResponse(
        compiled_template=result.compiled_template,
        compiled_fillings=result.compiled_fillings,
        bindings=result.bindings,
        diagnostics=[item.to_dict() for item in result.diagnostics],
    )


async def _analyze_template_response(req: AnalyzeRequest) -> AnalyzeResponse:
    kwargs = _build_generator_kwargs(
        json.dumps(req.config or {}, sort_keys=True, default=str)
    )
    analyzer = TemplateAnalyzer(
        llm_endpoint=kwargs.get("llm_endpoint", "http://localhost:8000/v1"),
        llm_api_key=kwargs.get("llm_api_key", "sk-no-key"),
        llm_model=kwargs.get("llm_model"),
        mock_mode=kwargs.get("mock_mode", False),
    )
    result = await analyzer.analyze(req.template)
    return AnalyzeResponse(template=result["template"], fillings=result["fillings"])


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
        LOGGER.exception("Unexpected error in /generate")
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
        LOGGER.exception("Unexpected error in /batch")
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@app.post("/templates/compile", response_model=CompileTemplateResponse)
async def compile_template_alias(req: CompileTemplateRequest) -> CompileTemplateResponse:
    try:
        return _compile_template_response(req)
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/compile-template", response_model=CompileTemplateResponse)
async def compile_template(req: CompileTemplateRequest) -> CompileTemplateResponse:
    try:
        return _compile_template_response(req)
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/templates/analyze", response_model=AnalyzeResponse)
async def analyze_template_alias(req: AnalyzeRequest) -> AnalyzeResponse:
    try:
        return await _analyze_template_response(req)
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        LOGGER.exception("Unexpected error in /templates/analyze")
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@app.post("/analyze-template", response_model=AnalyzeResponse)
async def analyze_template(req: AnalyzeRequest) -> AnalyzeResponse:
    try:
        return await _analyze_template_response(req)
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        LOGGER.exception("Unexpected error in /analyze-template")
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@app.post("/import-template", response_model=AnalyzeResponse)
async def import_template(
    file: UploadFile = File(..., description="Markdown template file (.md)"),
    auto_analyze: bool = Form(
        default=True,
        description="Whether to auto-analyze and insert placeholders",
    ),
    config: Optional[str] = Form(
        default=None,
        description="JSON-encoded generator config overrides",
    ),
) -> AnalyzeResponse:
    content = await file.read()
    markdown_text = content.decode("utf-8")

    if not auto_analyze:
        return AnalyzeResponse(template=markdown_text, fillings={})

    cfg = json.loads(config) if config else {}
    try:
        return await _analyze_template_response(AnalyzeRequest(template=markdown_text, config=cfg))
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        LOGGER.exception("Unexpected error in /import-template")
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@app.get("/templates")
async def list_templates() -> dict[str, list[dict[str, Any]]]:
    items = [
        {**item, "kind": "resource"}
        for item in workbench.list_templates()
    ]
    items.extend(
        {**item, "kind": "legacy"}
        for item in store.list_templates()
    )
    items.sort(key=lambda item: item.get("updated_at") or item.get("saved_at") or "", reverse=True)
    return {"templates": items}


@app.post("/templates")
async def create_template_resource(payload: TemplateResourcePayload) -> JSONResponse:
    try:
        _validate_template_payload(payload)
        record = workbench.create_template(
            name=payload.name,
            markdown_source=payload.markdown_source,
            fillings=payload.fillings,
            example_params=payload.example_params,
            note=payload.note,
        )
        return JSONResponse(status_code=201, content=record)
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/templates/save")
async def save_template(req: SaveTemplateRequest) -> dict[str, str]:
    try:
        filepath = store.save(req.template, req.fillings, name=req.name)
        return {"filename": filepath.name, "status": "saved"}
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        LOGGER.exception("Unexpected error in /templates/save")
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@app.get("/templates/{template_ref}")
async def get_template(template_ref: str) -> dict[str, Any]:
    if template_ref.isdigit():
        try:
            return workbench.get_template(int(template_ref))
        except ReportGenerationError:
            pass

    legacy_path = store.store_dir / template_ref
    if not legacy_path.exists():
        raise HTTPException(status_code=404, detail=f"Template file not found: {legacy_path}")

    try:
        return store.load(template_ref)
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.put("/templates/{template_id}")
async def update_template_resource(
    template_id: int,
    payload: TemplateResourcePayload,
) -> dict[str, Any]:
    try:
        _validate_template_payload(payload)
        return workbench.update_template(
            template_id,
            name=payload.name,
            markdown_source=payload.markdown_source,
            fillings=payload.fillings,
            example_params=payload.example_params,
            note=payload.note,
        )
    except ReportGenerationError as exc:
        if "not found" in str(exc).lower():
            raise _coerce_not_found(exc) from exc
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/templates/{template_ref}")
async def delete_template(template_ref: str) -> dict[str, Any]:
    if template_ref.isdigit():
        try:
            workbench.delete_template(int(template_ref))
            return {"id": int(template_ref), "status": "deleted"}
        except ReportGenerationError:
            pass

    store.delete(template_ref)
    return {"filename": template_ref, "status": "deleted"}


@app.get("/profiles")
async def list_profiles() -> dict[str, list[dict[str, Any]]]:
    return {"profiles": workbench.list_profiles()}


@app.post("/profiles")
async def create_profile(payload: ProfilePayload) -> JSONResponse:
    try:
        config = _validate_profile_config(payload.type, payload.config)
        record = workbench.create_profile(
            name=payload.name,
            profile_type=payload.type,
            config=config,
        )
        return JSONResponse(status_code=201, content=record)
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/profiles/{profile_id}")
async def get_profile(profile_id: int) -> dict[str, Any]:
    try:
        return workbench.get_profile(profile_id)
    except ReportGenerationError as exc:
        raise _coerce_not_found(exc) from exc


@app.put("/profiles/{profile_id}")
async def update_profile(profile_id: int, payload: ProfilePayload) -> dict[str, Any]:
    try:
        config = _validate_profile_config(payload.type, payload.config)
        return workbench.update_profile(
            profile_id,
            name=payload.name,
            profile_type=payload.type,
            config=config,
        )
    except ReportGenerationError as exc:
        if "not found" in str(exc).lower():
            raise _coerce_not_found(exc) from exc
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/profiles/{profile_id}")
async def delete_profile(profile_id: int) -> dict[str, Any]:
    try:
        workbench.delete_profile(profile_id)
    except ReportGenerationError as exc:
        raise _coerce_not_found(exc) from exc
    return {"id": profile_id, "status": "deleted"}


@app.get("/runs")
async def list_runs() -> dict[str, list[dict[str, Any]]]:
    return {"runs": [_summarize_run(run) for run in workbench.list_runs()]}


@app.get("/runs/{run_id}")
async def get_run(run_id: int) -> dict[str, Any]:
    try:
        return workbench.get_run(run_id)
    except ReportGenerationError as exc:
        raise _coerce_not_found(exc) from exc


@app.post("/runs")
async def create_run(req: RunCreateRequest) -> JSONResponse:
    try:
        profiles = _resolve_profiles(req.profile_ids)
        generator_config, output_dir = _collect_generator_config(profiles)

        if req.template_id is not None:
            template_record = workbench.get_template(req.template_id)
        else:
            draft = req.template
            assert draft is not None
            _validate_template_payload(draft)
            template_record = {
                "id": None,
                "name": draft.name,
                "markdown_source": draft.markdown_source,
                "fillings": draft.fillings,
                "example_params": draft.example_params,
                "note": draft.note,
                "revision": 0,
                "created_at": None,
                "updated_at": None,
            }

        effective_fillings = _merge_compiled_fillings(
            template_record["markdown_source"],
            template_record["fillings"],
        )
        _validate_runtime_fillings(workbench.workspace_dir, effective_fillings)

        rendered_template, rendered_fillings = _render_single_run_inputs(
            template_record["markdown_source"],
            template_record["fillings"],
            req.input_params,
        )

        step_logs: list[dict[str, Any]] = []
        _append_step(step_logs, "validated", "Request validated.")
        _append_step(step_logs, "template", f"Resolved template '{template_record['name']}'.")
        _append_step(step_logs, "profiles", f"Resolved {len(profiles)} profile(s).")

        run = workbench.create_run(
            template_id=req.template_id,
            mode=req.mode,
            input_params=req.input_params,
            template_snapshot=template_record,
            profile_snapshot=profiles,
            status="running",
            step_logs=step_logs,
        )

        output_path, output_relpath = _build_output_path(
            mode=req.mode,
            output_dir=output_dir,
            template_name=template_record["name"],
            run_id=run["id"],
        )
        _append_step(step_logs, "render", "Prepared generator inputs.")

        generator = _get_generator(generator_config)
        generator.dry_run = req.mode == "dry_run"

        try:
            rendered_markdown = await generator.generate(
                template=rendered_template,
                output=output_path,
                fillings=rendered_fillings,
            )
        except ReportGenerationError as exc:
            _append_step(step_logs, "failed", str(exc))
            failed = workbench.update_run(
                run["id"],
                status="failed",
                rendered_markdown=None,
                output_relpath=None,
                error_summary=str(exc),
                step_logs=step_logs,
            )
            return JSONResponse(status_code=201, content=failed)
        except Exception as exc:
            LOGGER.exception("Unexpected error in /runs")
            _append_step(step_logs, "failed", "Internal server error")
            failed = workbench.update_run(
                run["id"],
                status="failed",
                rendered_markdown=None,
                output_relpath=None,
                error_summary="Internal server error",
                step_logs=step_logs,
            )
            return JSONResponse(status_code=201, content=failed)

        _append_step(step_logs, "completed", "Run completed successfully.")
        completed = workbench.update_run(
            run["id"],
            status="succeeded",
            rendered_markdown=rendered_markdown,
            output_relpath=output_relpath,
            error_summary=None,
            step_logs=step_logs,
        )
        return JSONResponse(status_code=201, content=completed)
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def main() -> None:
    import uvicorn

    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()

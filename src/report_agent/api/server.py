"""FastAPI service for report generation and the single-user workbench."""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any, Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator

from report_agent.batch import BatchGenerator
from report_agent.core.security import validate_output_path, validate_relative_workspace_path
from report_agent.core.workbench_store import WorkbenchStore
from report_agent.exceptions import ReportGenerationError
from report_agent.fillers.registry import FillerRegistry
from report_agent.services.config_service import (
    build_generator_kwargs,
    get_generator,
)
from report_agent.services.deps import get_compiler, get_workbench
from report_agent.services.run_service import execute_run
from report_agent.services.template_service import (
    analyze_template_response,
    compile_template_response,
    decode_markdown_upload,
    summarize_run,
)
from report_agent.services.validation import (
    validate_profile_config,
    validate_template_payload,
)

LOGGER = logging.getLogger("report_agent")
route_app = FastAPI(title="Report Agent API", version="0.5.0")


@route_app.exception_handler(422)
async def validation_exception_handler(request, exc):
    LOGGER.warning("Validation error on %s %s: %s", request.method, request.url.path, exc)
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=422, content={"detail": str(exc)})

from report_agent.api.settings_router import router as settings_router
route_app.include_router(settings_router)

from report_agent.api.tools_router import router as tools_router
route_app.include_router(tools_router)


# ---------------------------------------------------------------------------
# Pydantic request / response models
# ---------------------------------------------------------------------------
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
    model_config = ConfigDict(extra="ignore")

    name: str = "Draft Template"
    markdown_source: str
    fillings: dict[str, dict[str, Any]] = Field(default_factory=dict)
    example_params: dict[str, Any] = Field(default_factory=dict)
    note: str | None = None


class RunCreateRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    mode: str
    template_id: int | None = None
    template: RunTemplateDraft | None = None
    profile_ids: list[int] = Field(default_factory=list)
    input_params: dict[str, Any] = Field(default_factory=dict)
    config: dict[str, Any] = Field(default_factory=dict)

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


# ---------------------------------------------------------------------------
# Internal helpers (thin wrappers over services)
# ---------------------------------------------------------------------------
def _coerce_not_found(exc: ReportGenerationError) -> HTTPException:
    return HTTPException(status_code=404, detail=str(exc))


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@route_app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok", fillers=FillerRegistry.list())


@route_app.get("/fillers")
async def list_fillers() -> dict[str, list[str]]:
    return {"fillers": FillerRegistry.list()}


@route_app.get("/fillers/schemas")
async def list_filler_schemas() -> dict[str, Any]:
    return {"schemas": FillerRegistry.list_schemas()}


@route_app.get("/fillers/{ftype}/schema")
async def get_filler_schema(ftype: str) -> dict[str, Any]:
    if ftype not in FillerRegistry.list():
        raise HTTPException(status_code=404, detail=f"Unknown filler type: {ftype}")
    return FillerRegistry.get_schema(ftype)


@route_app.post("/generate", response_model=GenerateResponse, deprecated=True)
async def generate(req: GenerateRequest) -> GenerateResponse:
    output_path = req.output_path or "report.docx"
    if not req.dry_run:
        validate_output_path(output_path, base_dir=Path.cwd())
    gen = get_generator(req.config)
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


@route_app.post("/batch", response_model=BatchResponse, deprecated=True)
async def batch(req: BatchRequest) -> BatchResponse:
    gen = get_generator(req.config)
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


@route_app.post("/templates/compile", response_model=CompileTemplateResponse, deprecated=True)
async def compile_template_alias(
    req: CompileTemplateRequest,
    compiler = Depends(get_compiler),
) -> CompileTemplateResponse:
    try:
        data = compile_template_response(req.template, req.config, compiler=compiler)
        return CompileTemplateResponse(**data)
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@route_app.post("/templates/analyze", response_model=AnalyzeResponse, deprecated=True)
async def analyze_template_alias(req: AnalyzeRequest) -> AnalyzeResponse:
    try:
        data = await analyze_template_response(req.template, req.config)
        return AnalyzeResponse(**data)
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        LOGGER.exception("Unexpected error in /templates/analyze")
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@route_app.post("/import-template", response_model=AnalyzeResponse, deprecated=True)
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
    try:
        content = await file.read()
        markdown_text = decode_markdown_upload(content)

        if not auto_analyze:
            return AnalyzeResponse(template=markdown_text, fillings={})

        cfg = json.loads(config) if config else {}
        data = await analyze_template_response(markdown_text, cfg)
        return AnalyzeResponse(**data)
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        LOGGER.exception("Unexpected error in /import-template")
        raise HTTPException(status_code=500, detail="Internal server error") from exc


@route_app.get("/templates")
async def list_templates(
    workbench: WorkbenchStore = Depends(get_workbench),
) -> dict[str, list[dict[str, Any]]]:
    items = workbench.list_templates()
    items.sort(key=lambda item: item.get("updated_at") or item.get("saved_at") or "", reverse=True)
    return {"templates": items}


@route_app.post("/templates")
async def create_template_resource(
    payload: TemplateResourcePayload,
    workbench: WorkbenchStore = Depends(get_workbench),
    compiler = Depends(get_compiler),
) -> JSONResponse:
    try:
        validate_template_payload(payload, compiler=compiler, workbench=workbench)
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


@route_app.get("/templates/{template_ref}")
async def get_template(
    template_ref: str,
    workbench: WorkbenchStore = Depends(get_workbench),
) -> dict[str, Any]:
    if not template_ref.isdigit():
        raise HTTPException(status_code=400, detail="Template ref must be a numeric ID.")
    try:
        return workbench.get_template(int(template_ref))
    except ReportGenerationError as exc:
        if "not found" in str(exc).lower():
            raise HTTPException(status_code=404, detail=f"Template not found: {template_ref}")
        raise HTTPException(status_code=400, detail=str(exc))


@route_app.put("/templates/{template_id}")
async def update_template_resource(
    template_id: int,
    payload: TemplateResourcePayload,
    workbench: WorkbenchStore = Depends(get_workbench),
    compiler = Depends(get_compiler),
) -> dict[str, Any]:
    try:
        validate_template_payload(payload, compiler=compiler, workbench=workbench)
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


@route_app.delete("/templates/{template_ref}")
async def delete_template(
    template_ref: str,
    workbench: WorkbenchStore = Depends(get_workbench),
) -> dict[str, Any]:
    if not template_ref.isdigit():
        raise HTTPException(status_code=400, detail="Template ref must be a numeric ID.")
    try:
        workbench.delete_template(int(template_ref))
        return {"id": int(template_ref), "status": "deleted"}
    except ReportGenerationError as exc:
        if "not found" in str(exc).lower():
            raise HTTPException(status_code=404, detail=f"Template not found: {template_ref}")
        raise HTTPException(status_code=400, detail=str(exc))


@route_app.get("/profiles", deprecated=True)
async def list_profiles(
    workbench: WorkbenchStore = Depends(get_workbench),
) -> dict[str, list[dict[str, Any]]]:
    return {"profiles": workbench.list_profiles()}


@route_app.post("/profiles", deprecated=True)
async def create_profile(
    payload: ProfilePayload,
    workbench: WorkbenchStore = Depends(get_workbench),
) -> JSONResponse:
    try:
        config = validate_profile_config(payload.type, payload.config, workbench=workbench)
        record = workbench.create_profile(
            name=payload.name,
            profile_type=payload.type,
            config=config,
        )
        return JSONResponse(status_code=201, content=record)
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@route_app.get("/profiles/{profile_id}", deprecated=True)
async def get_profile(
    profile_id: int,
    workbench: WorkbenchStore = Depends(get_workbench),
) -> dict[str, Any]:
    try:
        return workbench.get_profile(profile_id)
    except ReportGenerationError as exc:
        raise _coerce_not_found(exc) from exc


@route_app.put("/profiles/{profile_id}", deprecated=True)
async def update_profile(
    profile_id: int,
    payload: ProfilePayload,
    workbench: WorkbenchStore = Depends(get_workbench),
) -> dict[str, Any]:
    try:
        config = validate_profile_config(payload.type, payload.config, workbench=workbench)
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


@route_app.delete("/profiles/{profile_id}", deprecated=True)
async def delete_profile(
    profile_id: int,
    workbench: WorkbenchStore = Depends(get_workbench),
) -> dict[str, Any]:
    try:
        workbench.delete_profile(profile_id)
    except ReportGenerationError as exc:
        raise _coerce_not_found(exc) from exc
    return {"id": profile_id, "status": "deleted"}


@route_app.get("/runs")
async def list_runs(
    workbench: WorkbenchStore = Depends(get_workbench),
) -> dict[str, list[dict[str, Any]]]:
    return {"runs": [summarize_run(run) for run in workbench.list_runs()]}


@route_app.get("/runs/{run_id}")
async def get_run(
    run_id: int,
    workbench: WorkbenchStore = Depends(get_workbench),
) -> dict[str, Any]:
    try:
        return workbench.get_run(run_id)
    except ReportGenerationError as exc:
        raise _coerce_not_found(exc) from exc


@route_app.delete("/runs/{run_id}")
async def delete_run(
    run_id: int,
    workbench: WorkbenchStore = Depends(get_workbench),
) -> dict[str, str]:
    try:
        workbench.delete_run(run_id)
        return {"status": "deleted"}
    except ReportGenerationError as exc:
        raise _coerce_not_found(exc) from exc


@route_app.post("/runs/{run_id}/retry")
async def retry_run(
    run_id: int,
    workbench: WorkbenchStore = Depends(get_workbench),
) -> JSONResponse:
    try:
        from report_agent.services.run_service import retry_run as do_retry
        result = await do_retry(workbench, run_id)
        return JSONResponse(status_code=201, content=result)
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@route_app.post("/runs")
async def create_run(
    req: RunCreateRequest,
    workbench: WorkbenchStore = Depends(get_workbench),
    compiler = Depends(get_compiler),
) -> JSONResponse:
    try:
        if req.template_id is not None:
            template_record = workbench.get_template(req.template_id)
        else:
            draft = req.template
            if draft is None:
                raise HTTPException(status_code=400, detail="template is required when template_id is not provided")
            validate_template_payload(draft, compiler=compiler, workbench=workbench)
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

        result = await execute_run(
            workbench=workbench,
            template_record=template_record,
            profile_ids=req.profile_ids,
            input_params=req.input_params,
            mode=req.mode,
            fallback_config=req.config,
        )

        return JSONResponse(status_code=201, content=result)
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@route_app.get("/download/{path:path}")
async def download_file(
    path: str,
    workbench: WorkbenchStore = Depends(get_workbench),
):
    try:
        target = validate_relative_workspace_path(
            path, workbench.workspace_dir
        )
    except (ValueError, ReportGenerationError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not target.exists():
        raise HTTPException(status_code=404, detail="File not found.")
    if not target.is_file():
        raise HTTPException(status_code=400, detail="Not a file.")

    return FileResponse(
        path=str(target),
        filename=target.name,
        media_type="application/octet-stream",
    )


def register_routes(app: FastAPI) -> None:
    for middleware in reversed(route_app.user_middleware):
        app.add_middleware(middleware.cls, *middleware.args, **middleware.kwargs)
    app.exception_handlers.update(route_app.exception_handlers)
    app.router.routes.extend(route_app.router.routes)


def main() -> None:
    import uvicorn

    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run(app, host=host, port=port)


from report_agent.api.app_factory import create_app as _create_app

app = _create_app()


if __name__ == "__main__":
    main()

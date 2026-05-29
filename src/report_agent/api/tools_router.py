"""Stateless tool endpoints (analyze, compile, validate, suggestions)."""
from __future__ import annotations

import json
from typing import Any, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from report_agent.exceptions import ReportGenerationError
from report_agent.core.template_compiler import TemplateCompiler
from report_agent.core.workbench_store import WorkbenchStore
from report_agent.services.deps import get_compiler
from report_agent.services.deps import get_workbench
from report_agent.services.validation import build_validation_result
from report_agent.services.workbench_service import build_suggestions
from report_agent.services.template_service import (
    analyze_template_response,
    compile_template_response,
    decode_markdown_upload,
)

router = APIRouter(prefix="/api", tags=["tools"])


class AnalyzeRequest(BaseModel):
    template: str = Field(..., description="Markdown text to analyze")
    config: Optional[dict[str, Any]] = None


class CompileRequest(BaseModel):
    template: str = Field(..., description="Markdown template text")
    config: Optional[dict[str, Any]] = None


class WorkbenchSyncRequest(BaseModel):
    draft: dict[str, Any]
    settings: Optional[dict[str, Any]] = None


class ValidateRequest(BaseModel):
    mode: str
    template: dict[str, Any]


class SuggestionRequest(BaseModel):
    template: str
    config: Optional[dict[str, Any]] = None


@router.post("/analyze")
async def analyze(req: AnalyzeRequest) -> dict[str, Any]:
    try:
        return await analyze_template_response(req.template, req.config)
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/analyze/upload")
async def analyze_upload(
    file: UploadFile = File(...),
    auto_analyze: bool = Form(default=True),
    config: Optional[str] = Form(default=None),
) -> dict[str, Any]:
    try:
        content = await file.read()
        markdown_text = decode_markdown_upload(content)
        if not auto_analyze:
            return {"template": markdown_text, "fillings": {}}
        cfg = json.loads(config) if config else {}
        return await analyze_template_response(markdown_text, cfg)
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/compile")
async def compile_template(
    req: CompileRequest,
    compiler: TemplateCompiler = Depends(get_compiler),
) -> dict[str, Any]:
    try:
        return compile_template_response(req.template, req.config, compiler=compiler)
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/workbench/sync")
async def sync_workbench(
    req: WorkbenchSyncRequest,
    workbench: WorkbenchStore = Depends(get_workbench),
    compiler: TemplateCompiler = Depends(get_compiler),
) -> dict[str, Any]:
    draft = req.draft
    settings = req.settings or {}
    template_payload = {
        "name": draft.get("name", "Untitled"),
        "markdown_source": draft.get("markdown_source", ""),
        "fillings": draft.get("fillings", {}),
        "example_params": draft.get("example_params", {}),
        "note": draft.get("note"),
    }

    if settings:
        workbench.update_settings(settings)

    template_id = draft.get("template_id")
    if template_id:
        record = workbench.update_template(
            int(template_id),
            **template_payload,
        )
    else:
        record = workbench.create_template(**template_payload)

    validation = build_validation_result(
        mode="dry_run",
        template=record,
        workbench=workbench,
        compiler=compiler,
    )
    return {
        "draft": {
            "template_id": record["id"],
            "name": record["name"],
            "markdown_source": record["markdown_source"],
            "fillings": record["fillings"],
            "example_params": record["example_params"],
            "note": record["note"],
            "dirty": False,
        },
        "settings": workbench.get_settings(),
        "validation": None if validation["ok"] else validation,
    }


@router.post("/validate")
async def validate_workbench(
    req: ValidateRequest,
    workbench: WorkbenchStore = Depends(get_workbench),
    compiler: TemplateCompiler = Depends(get_compiler),
) -> dict[str, Any]:
    return build_validation_result(
        mode=req.mode,
        template=req.template,
        workbench=workbench,
        compiler=compiler,
    )


@router.post("/analyze/suggestions")
async def analyze_suggestions(req: SuggestionRequest) -> dict[str, Any]:
    try:
        return {"suggestions": await build_suggestions(template=req.template, config=req.config)}
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

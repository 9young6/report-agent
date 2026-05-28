"""Stateless tool endpoints (analyze, compile)."""
from __future__ import annotations

import json
from typing import Any, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from report_agent.exceptions import ReportGenerationError
from report_agent.core.template_compiler import TemplateCompiler
from report_agent.services.deps import get_compiler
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

"""Tests for TemplateAnalyzer."""
from __future__ import annotations

import pytest

from report_agent.core.analyzer import TemplateAnalyzer


@pytest.mark.asyncio
async def test_analyze_mock_detects_long_paragraphs():
    md = (
        "# Report\n\n"
        "## Overview\n\n"
        "This is a very long paragraph that should be detected as content needing a placeholder "
        "because it contains a lot of detailed information suitable for AI generation.\n\n"
        "- list item should not be replaced\n\n"
        "## Data\n\n"
        "| A | B |\n|---|---|\n| 1 | 2 |\n"
    )
    analyzer = TemplateAnalyzer(mock_mode=True)
    result = await analyzer.analyze(md)

    assert "{% auto_para_0 %}" in result["template"]
    assert "auto_para_0" in result["fillings"]
    assert result["fillings"]["auto_para_0"]["type"] == "llm"
    assert result["fillings"]["auto_para_0"]["scene"] == "default"
    # Table and list lines should NOT become placeholders
    assert result["template"].count("{%") == 1


@pytest.mark.asyncio
async def test_analyze_mock_no_long_paragraphs():
    md = "# Title\n\n- item one\n- item two"
    analyzer = TemplateAnalyzer(mock_mode=True)
    result = await analyzer.analyze(md)

    assert result["template"] == md
    assert result["fillings"] == {}


@pytest.mark.asyncio
async def test_parse_response_valid_json():
    analyzer = TemplateAnalyzer()
    raw = (
        '{"template": "# T\\n\\n{% a %}", '
        '"fillings": {"a": {"type": "rag", "scene": "industry_trend"}}}'
    )
    result = analyzer._parse_response(raw, "original")
    assert result["template"] == "# T\n\n{% a %}"
    assert "a" in result["fillings"]


@pytest.mark.asyncio
async def test_parse_response_code_block():
    analyzer = TemplateAnalyzer()
    raw = '```json\n{"template": "{% x %}", "fillings": {}}\n```'
    result = analyzer._parse_response(raw, "original")
    assert "{% x %}" in result["template"]


@pytest.mark.asyncio
async def test_parse_response_invalid_json_fallback():
    analyzer = TemplateAnalyzer()
    result = analyzer._parse_response("not json", "fallback_md")
    assert result["template"] == "fallback_md"
    assert result["fillings"] == {}


@pytest.mark.asyncio
async def test_parse_response_enriches_rag_preset():
    analyzer = TemplateAnalyzer()
    raw = (
        '{"template": "{% r %}", '
        '"fillings": {"r": {"type": "rag", "scene": "industry_trend"}}}'
    )
    result = analyzer._parse_response(raw, "")
    cfg = result["fillings"]["r"]
    assert cfg["type"] == "rag"
    assert "post_process" in cfg
    assert "system_prompt" in cfg["post_process"]
    assert "行业分析师" in cfg["post_process"]["system_prompt"]


@pytest.mark.asyncio
async def test_parse_response_enriches_llm_preset():
    analyzer = TemplateAnalyzer()
    raw = (
        '{"template": "{% l %}", '
        '"fillings": {"l": {"type": "llm", "scene": "executive_summary"}}}'
    )
    result = analyzer._parse_response(raw, "")
    cfg = result["fillings"]["l"]
    assert cfg["type"] == "llm"
    assert "system_prompt" in cfg
    assert "执行摘要" in cfg["system_prompt"]

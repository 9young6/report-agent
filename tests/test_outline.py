"""Tests for outline extraction and LLM context building."""
from __future__ import annotations

import pytest

from report_agent.core.outline import build_llm_context, extract_document_outline
from report_agent.fillers.result import FillerResult


SIMPLE_TEMPLATE = """# Report

{% summary type="llm" %}

## Section A

Some text.
{% data_table type="table" %}

## Section B

{% chart type="image" %}
"""


def test_extract_document_outline_basic():
    outline = extract_document_outline(SIMPLE_TEMPLATE)
    assert len(outline) == 3
    assert outline[0].level == 1
    assert outline[0].text == "Report"
    assert outline[0].placeholder_names == ["summary"]
    assert outline[1].level == 2
    assert outline[1].text == "Section A"
    assert outline[1].placeholder_names == ["data_table"]
    assert outline[2].level == 2
    assert outline[2].text == "Section B"
    assert outline[2].placeholder_names == ["chart"]


def test_extract_document_outline_no_headings():
    outline = extract_document_outline("{% foo %}\n\njust text")
    assert outline == []


def test_extract_document_outline_multiple_placeholders_same_section():
    text = "# H1\n{% a %} {% b %}\n## H2\n{% c %}"
    outline = extract_document_outline(text)
    assert len(outline) == 2
    assert outline[0].placeholder_names == ["a", "b"]
    assert outline[1].placeholder_names == ["c"]


def test_build_llm_context_finds_section():
    prior = {
        "summary": FillerResult(value="exec summary", mime_type="text/markdown"),
    }
    ctx = build_llm_context(SIMPLE_TEMPLATE, "data_table", prior)
    assert ctx["section_title"] == "Section A"
    assert "Report" in ctx["document_outline"]
    assert "Section A" in ctx["document_outline"]
    assert "Section B" in ctx["document_outline"]
    assert "● Section A" in ctx["document_outline"]
    assert "○ Section B" in ctx["document_outline"]


def test_build_llm_context_rendered_results():
    prior = {
        "summary": FillerResult(value="exec summary text", mime_type="text/markdown"),
    }
    ctx = build_llm_context(SIMPLE_TEMPLATE, "chart", prior)
    assert "summary" in ctx["rendered_results"]
    assert "exec summary text" in ctx["rendered_results"]


def test_build_llm_context_unknown_placeholder():
    ctx = build_llm_context(SIMPLE_TEMPLATE, "unknown", {})
    assert ctx["section_title"] == ""
    assert ctx["rendered_results"] == ""


def test_build_llm_context_empty_prior():
    ctx = build_llm_context(SIMPLE_TEMPLATE, "summary", {})
    assert ctx["rendered_results"] == ""


def test_build_llm_context_truncates_long_results():
    long_text = "x" * 1000
    prior = {"prev": FillerResult(value=long_text, mime_type="text/markdown")}
    ctx = build_llm_context(SIMPLE_TEMPLATE, "data_table", prior)
    rendered = ctx["rendered_results"]
    assert len(rendered) < 700  # 500 chars + markdown wrapper

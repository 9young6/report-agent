"""Tests for ReportGenerator."""
from __future__ import annotations

import pytest
import yaml

from report_agent.generator import ReportGenerationError, ReportGenerator


@pytest.mark.asyncio
async def test_mock_mode_all_types(tmp_path):
    """Test all three filling types in mock mode."""
    gen = ReportGenerator(mock_mode=True)

    template = "{% revenue %}\n{% growth %}\n{% summary %}"
    output = tmp_path / "report.docx"

    rendered = await gen.generate(
        template=template,
        output=output,
        fillings={
            "revenue": {"type": "rag", "query": "test", "dataset_id": "ds1"},
            "growth": {"type": "calc", "expression": "1 + 1"},
            "summary": {"type": "llm", "prompt": "Summarize"},
        },
    )

    assert "[MOCK RAG]" in rendered
    assert "[MOCK CALC]" in rendered
    assert "[MOCK LLM]" in rendered
    assert output.exists()


@pytest.mark.asyncio
async def test_calc_with_csv(tmp_path):
    """Test calc filling with a real CSV file."""
    csv = tmp_path / "data.csv"
    csv.write_text("year,revenue\n2022,100\n2023,150\n")

    gen = ReportGenerator()
    template = "{% result %}"
    output = tmp_path / "report.docx"

    rendered = await gen.generate(
        template=template,
        output=output,
        fillings={
            "result": {
                "type": "calc",
                "source": str(csv),
                "expression": "df[df['year']==2023]['revenue'].values[0]",
            }
        },
    )

    assert "150" in rendered


@pytest.mark.asyncio
async def test_missing_placeholder_raises(tmp_path):
    """Template has a placeholder not configured in fillings."""
    gen = ReportGenerator(mock_mode=True)

    with pytest.raises(ReportGenerationError) as exc_info:
        await gen.generate(
            template="{% missing %}",
            output=tmp_path / "out.docx",
            fillings={},
        )

    assert "missing" in str(exc_info.value)


@pytest.mark.asyncio
async def test_unconfigured_placeholder_type_raises_clear_error(tmp_path):
    gen = ReportGenerator(mock_mode=True)

    with pytest.raises(ReportGenerationError) as exc_info:
        await gen.generate(
            template="{% summary %}",
            output=tmp_path / "out.docx",
            fillings={"summary": {"type": None}},
        )

    assert "summary" in str(exc_info.value)
    assert "filler type" in str(exc_info.value)


@pytest.mark.asyncio
async def test_extra_placeholder_warns(caplog, tmp_path):
    """Fillings has a placeholder not used in template."""
    gen = ReportGenerator(mock_mode=True)
    output = tmp_path / "out.docx"

    with caplog.at_level("WARNING", logger="report_agent.generator"):
        await gen.generate(
            template="{% used %}",
            output=output,
            fillings={
                "used": {"type": "llm", "prompt": "x"},
                "extra": {"type": "llm", "prompt": "y"},
            },
        )
    assert "extra" in caplog.text


@pytest.mark.asyncio
async def test_post_process_mock(tmp_path):
    """Test post_process with mock mode."""
    gen = ReportGenerator(mock_mode=True)

    template = "{% data %}"
    output = tmp_path / "report.docx"

    rendered = await gen.generate(
        template=template,
        output=output,
        fillings={
            "data": {
                "type": "rag",
                "query": "test",
                "dataset_id": "ds1",
                "post_process": {"system_prompt": "Polish:"},
            }
        },
    )

    assert "[MOCK RAG]" in rendered
    assert "[MOCK]" in rendered  # post_process triggers LLM mock


@pytest.mark.asyncio
async def test_dry_run_does_not_write_file(tmp_path):
    """dry_run should not create the output file."""
    gen = ReportGenerator(mock_mode=True, dry_run=True)
    output = tmp_path / "should_not_exist.docx"

    rendered = await gen.generate(
        template="{% x %}",
        output=output,
        fillings={"x": {"type": "llm", "prompt": "hi"}},
    )

    assert "[MOCK LLM]" in rendered
    assert not output.exists()


def test_from_config(tmp_path):
    """Test loading generator from YAML config file."""
    cfg = {
        "ragflow_endpoint": "http://ragflow:9380",
        "llm_endpoint": "http://vllm:8000/v1",
        "llm_model": "qwen",
        "mock_mode": True,
        "font_name": "Microsoft YaHei",
    }
    cfg_path = tmp_path / "cfg.yaml"
    cfg_path.write_text(yaml.dump(cfg), encoding="utf-8")

    gen = ReportGenerator.from_config(cfg_path)
    assert gen.ragflow_endpoint == "http://ragflow:9380"
    assert gen.llm_endpoint == "http://vllm:8000/v1"
    assert gen.llm_model == "qwen"
    assert gen.mock_mode is True
    assert gen.font_name == "Microsoft YaHei"

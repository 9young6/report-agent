"""Tests for batch report generation."""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from report_agent.batch import BatchGenerator
from report_agent.generator import ReportGenerationError, ReportGenerator


@pytest.mark.asyncio
async def test_batch_two_params(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    template = tmp_path / "tmpl.md"
    template.write_text("Hello {% name %}, welcome to {% city %}!", encoding="utf-8")

    gen = ReportGenerator(mock_mode=True)
    batch = BatchGenerator(gen)
    outputs = await batch.run(
        template=template,
        fillings={
            "name": {"type": "llm", "prompt": "Name: {{name}}"},
            "city": {"type": "llm", "prompt": "City: {{city}}"},
        },
        params={
            "name": ["Alice", "Bob"],
            "city": ["Beijing"],
        },
        output_pattern="{{name}}_{{city}}.docx",
        output_dir=tmp_path,
    )

    assert len(outputs) == 2
    assert (tmp_path / "Alice_Beijing.docx").exists()
    assert (tmp_path / "Bob_Beijing.docx").exists()


@pytest.mark.asyncio
async def test_batch_missing_param_raises():
    gen = ReportGenerator(mock_mode=True)
    batch = BatchGenerator(gen)
    with pytest.raises(ReportGenerationError) as exc_info:
        await batch.run(
            template="{% x %}",
            fillings={"x": {"type": "llm", "prompt": "{{missing}}"}},
            params={},
            output_pattern="out.docx",
        )
    assert "参数矩阵为空" in str(exc_info.value)


@pytest.mark.asyncio
async def test_batch_undeclared_var_raises():
    gen = ReportGenerator(mock_mode=True)
    batch = BatchGenerator(gen)
    with pytest.raises(ReportGenerationError) as exc_info:
        await batch.run(
            template="{% x %}",
            fillings={"x": {"type": "llm", "prompt": "{{undeclared}}"}},
            params={"name": ["A"]},
            output_pattern="{{name}}.docx",
        )
    assert "undeclared" in str(exc_info.value)


@pytest.mark.asyncio
async def test_batch_undeclared_template_var_raises():
    gen = ReportGenerator(mock_mode=True)
    batch = BatchGenerator(gen)
    with pytest.raises(ReportGenerationError) as exc_info:
        await batch.run(
            template="# {{company}}\n\n{% x %}",
            fillings={"x": {"type": "llm", "prompt": "hello"}},
            params={"name": ["A"]},
            output_pattern="{{name}}.docx",
        )
    assert "company" in str(exc_info.value)


@pytest.mark.asyncio
async def test_batch_renders_template_body_before_compile(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    template = tmp_path / "tmpl.md"
    template.write_text(
        "# {{company}} {{year}}\n\n"
        "{% summary %}\n\n"
        "```report-agent\n"
        "type: llm\n"
        'prompt: "Summary for {{company}} in {{year}}"\n'
        "```\n",
        encoding="utf-8",
    )

    gen = ReportGenerator(mock_mode=True)
    captured: list[dict[str, object]] = []

    async def fake_generate(*, template, output, fillings=None, config_path=None):
        captured.append(
            {
                "template": template,
                "fillings": fillings,
                "output": Path(output),
            }
        )
        Path(output).write_text("ok", encoding="utf-8")
        return str(template)

    monkeypatch.setattr(gen, "generate", fake_generate)

    batch = BatchGenerator(gen)
    outputs = await batch.run(
        template=template,
        fillings={},
        params={"company": ["ACME"], "year": [2025]},
        output_pattern="{{company}}_{{year}}.docx",
        output_dir=tmp_path,
    )

    assert len(outputs) == 1
    assert captured[0]["output"].name == "ACME_2025.docx"
    assert "# ACME 2025" in captured[0]["template"]
    assert 'prompt: "Summary for ACME in 2025"' in captured[0]["template"]


@pytest.mark.asyncio
async def test_batch_from_config(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    template = tmp_path / "tmpl.md"
    template.write_text("Report for {% item %}", encoding="utf-8")

    config = tmp_path / "cfg.yaml"
    cfg = {
        "mock_mode": True,
        "fillings": {
            "item": {"type": "llm", "prompt": "Item: {{item}}"},
        },
        "batch": {
            "params": {"item": ["Q1", "Q2"]},
            "output_pattern": "report_{{item}}.docx",
        },
    }
    config.write_text(yaml.safe_dump(cfg), encoding="utf-8")

    batch_gen = BatchGenerator.from_config(config)
    outputs = await batch_gen.run_from_config(
        template=template,
        output_dir=tmp_path,
    )

    assert len(outputs) == 2
    assert (tmp_path / "report_Q1.docx").exists()
    assert (tmp_path / "report_Q2.docx").exists()

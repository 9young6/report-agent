"""Integration tests for the report generation pipeline."""
from __future__ import annotations

import pytest

# Trigger node registration
import report_agent.nodes  # noqa: F401
from report_agent.core.config import WorkflowConfig
from report_agent.core.exporter import MarkdownExporter
from report_agent.core.parser import TemplateParser
from report_agent.core.scheduler import DAGScheduler


@pytest.mark.asyncio
async def test_end_to_end_pipeline(tmp_path):
    """Test parser + scheduler + exporter pipeline without real LLM/RAG."""
    workflow = WorkflowConfig(
        nodes=[
            {"id": "calc", "type": "calc", "config": {"expression": "10 + 5"}},
            {"id": "calc2", "type": "calc", "config": {"expression": "calc * 2"}},
        ],
        edges=[{"from": "calc", "to": "calc2"}],
    )

    template = "Result 1: {% calc %}\nResult 2: {% calc2 %}"
    parser = TemplateParser(template)
    placeholders = parser.parse()
    assert len(placeholders) == 2
    assert placeholders[0].node_id == "calc"
    assert placeholders[1].node_id == "calc2"

    scheduler = DAGScheduler(workflow)
    results = await scheduler.run()
    assert results["calc"]["result"] == 15
    assert results["calc2"]["result"] == 30

    rendered = parser.render(results)
    assert "Result 1: 15" in rendered
    assert "Result 2: 30" in rendered

    exporter = MarkdownExporter()
    out = tmp_path / "test.docx"
    exporter.export(rendered, str(out))
    assert out.exists()


def test_parser_render_with_defaults():
    """Test parser default value handling."""
    template = "{% missing | default('数据待补充') %}"
    parser = TemplateParser(template)
    placeholders = parser.parse()
    assert len(placeholders) == 1
    assert placeholders[0].default == "数据待补充"

    rendered = parser.render({})
    assert rendered == "数据待补充"

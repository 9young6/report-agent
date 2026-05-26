"""Tests for filler plugin system and built-in fillers."""
from __future__ import annotations

import pytest

from report_agent.fillers.base import BaseFiller
from report_agent.fillers.registry import FillerRegistry, register_filler
from httpx import Response
from report_agent.generator import ReportGenerationError, ReportGenerator


def test_register_and_list():
    """Register a custom filler and verify it appears in list."""
    assert "weather" not in FillerRegistry.list()

    @register_filler("weather")
    class WeatherFiller(BaseFiller):
        async def fill(self, name: str, config: dict) -> str:
            return f"Sunny in {config.get('city', 'Beijing')}"

    try:
        assert "weather" in FillerRegistry.list()
    finally:
        # teardown: remove to avoid polluting global state for other tests
        del FillerRegistry._fillers["weather"]


@pytest.mark.asyncio
async def test_rag_filler_mock(tmp_path):
    gen = ReportGenerator(mock_mode=True)
    rendered = await gen.generate(
        template="{% data %}",
        output=tmp_path / "out.docx",
        fillings={"data": {"type": "rag", "query": "test", "dataset_id": "ds1"}},
    )
    assert "[MOCK RAG]" in rendered


@pytest.mark.asyncio
async def test_calc_filler_mock(tmp_path):
    gen = ReportGenerator(mock_mode=True)
    rendered = await gen.generate(
        template="{% result %}",
        output=tmp_path / "out.docx",
        fillings={"result": {"type": "calc", "expression": "2 + 3"}},
    )
    assert "[MOCK CALC]" in rendered


@pytest.mark.asyncio
async def test_llm_filler_mock(tmp_path):
    gen = ReportGenerator(mock_mode=True)
    rendered = await gen.generate(
        template="{% text %}",
        output=tmp_path / "out.docx",
        fillings={"text": {"type": "llm", "prompt": "Hello"}},
    )
    assert "[MOCK LLM]" in rendered


@pytest.mark.asyncio
async def test_db_filler_mock(tmp_path):
    gen = ReportGenerator(mock_mode=True)
    rendered = await gen.generate(
        template="{% data %}",
        output=tmp_path / "out.docx",
        fillings={
            "data": {
                "type": "db",
                "connection_string": "sqlite:///test.db",
                "query": "SELECT * FROM users",
            }
        },
    )
    assert "[MOCK DB]" in rendered


@pytest.mark.asyncio
async def test_table_filler_mock(tmp_path):
    gen = ReportGenerator(mock_mode=True)
    rendered = await gen.generate(
        template="{% data %}",
        output=tmp_path / "out.docx",
        fillings={"data": {"type": "table", "source": "data.csv"}},
    )
    assert "[MOCK TABLE]" in rendered


@pytest.mark.asyncio
async def test_image_filler_mock(tmp_path):
    gen = ReportGenerator(mock_mode=True)
    rendered = await gen.generate(
        template="{% img %}",
        output=tmp_path / "out.docx",
        fillings={"img": {"type": "image", "source": "http://example.com/a.png"}},
    )
    assert "[MOCK IMAGE]" in rendered


@pytest.mark.asyncio
async def test_calc_filler_with_csv(tmp_path):
    csv = tmp_path / "data.csv"
    csv.write_text("a,b\n1,2\n3,4\n")
    gen = ReportGenerator()
    rendered = await gen.generate(
        template="{% result %}",
        output=tmp_path / "out.docx",
        fillings={
            "result": {
                "type": "calc",
                "source": str(csv),
                "expression": "df['a'].sum()",
            }
        },
    )
    assert "4" in rendered


@pytest.mark.asyncio
async def test_table_filler_with_csv(tmp_path):
    csv = tmp_path / "data.csv"
    csv.write_text("name,score\nAlice,90\nBob,85\n")
    gen = ReportGenerator()
    rendered = await gen.generate(
        template="{% data %}",
        output=tmp_path / "out.docx",
        fillings={
            "data": {
                "type": "table",
                "source": str(csv),
            }
        },
    )
    assert "Alice" in rendered
    assert "90" in rendered
    assert "|" in rendered  # Markdown table


@pytest.mark.asyncio
async def test_table_filler_with_columns(tmp_path):
    csv = tmp_path / "data.csv"
    csv.write_text("name,score,age\nAlice,90,30\nBob,85,25\n")
    gen = ReportGenerator()
    rendered = await gen.generate(
        template="{% data %}",
        output=tmp_path / "out.docx",
        fillings={
            "data": {
                "type": "table",
                "source": str(csv),
                "columns": ["name", "score"],
            }
        },
    )
    assert "Alice" in rendered
    assert "age" not in rendered


@pytest.mark.asyncio
async def test_db_filler_sql_injection_blocked(tmp_path):
    gen = ReportGenerator()
    with pytest.raises(ReportGenerationError) as exc_info:
        await gen.generate(
            template="{% data %}",
            output=tmp_path / "out.docx",
            fillings={
                "data": {
                    "type": "db",
                    "connection_string": "sqlite:///:memory:",
                    "query": "DROP TABLE users",
                }
            },
        )
    assert "只允许 SELECT" in str(exc_info.value)


@pytest.mark.asyncio
async def test_missing_filler_type_raises(tmp_path):
    gen = ReportGenerator(mock_mode=True)
    with pytest.raises(ReportGenerationError) as exc_info:
        await gen.generate(
            template="{% x %}",
            output=tmp_path / "out.docx",
            fillings={"x": {"type": "nonexistent"}},
        )
    assert "Unknown filler type" in str(exc_info.value)


@pytest.mark.asyncio
async def test_post_process_mock(tmp_path):
    gen = ReportGenerator(mock_mode=True)
    rendered = await gen.generate(
        template="{% data %}",
        output=tmp_path / "out.docx",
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
    assert "[MOCK]" in rendered


@pytest.mark.asyncio
async def test_db_filler_json_output(tmp_path):
    import sqlite3

    db_path = tmp_path / "test.db"
    conn = sqlite3.connect(str(db_path))
    conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
    conn.execute("INSERT INTO users VALUES (1, 'Alice'), (2, 'Bob')")
    conn.commit()
    conn.close()

    gen = ReportGenerator()
    rendered = await gen.generate(
        template="{% data %}",
        output=tmp_path / "out.docx",
        fillings={
            "data": {
                "type": "db",
                "connection_string": f"sqlite:///{db_path}",
                "query": "SELECT * FROM users",
                "output_format": "json",
            }
        },
    )
    assert '"id"' in rendered or "Alice" in rendered


@pytest.mark.asyncio
async def test_table_filler_with_sql(tmp_path):
    import sqlite3

    db_path = tmp_path / "test.db"
    conn = sqlite3.connect(str(db_path))
    conn.execute("CREATE TABLE scores (name TEXT, score INTEGER)")
    conn.execute("INSERT INTO scores VALUES ('Alice', 90), ('Bob', 85)")
    conn.commit()
    conn.close()

    gen = ReportGenerator()
    rendered = await gen.generate(
        template="{% data %}",
        output=tmp_path / "out.docx",
        fillings={
            "data": {
                "type": "table",
                "source_type": "sql",
                "connection_string": f"sqlite:///{db_path}",
                "sql_query": "SELECT * FROM scores",
            }
        },
    )
    assert "Alice" in rendered
    assert "90" in rendered
    assert "|" in rendered


@pytest.mark.asyncio
async def test_image_filler_download(tmp_path, respx_mock):
    respx_mock.get("https://example.com/img.png").mock(
        return_value=Response(200, content=b"\x89PNG\r\n\x1a\n")
    )
    gen = ReportGenerator()
    rendered = await gen.generate(
        template="{% img %}",
        output=tmp_path / "out.docx",
        fillings={
            "img": {
                "type": "image",
                "source": "https://example.com/img.png",
                "output_dir": str(tmp_path),
            }
        },
    )
    assert "![img]" in rendered
    assert any(f.name.startswith("img_") for f in tmp_path.iterdir())


@pytest.mark.asyncio
async def test_db_filler_sql_injection_semicolon_blocked(tmp_path):
    gen = ReportGenerator()
    with pytest.raises(ReportGenerationError) as exc_info:
        await gen.generate(
            template="{% data %}",
            output=tmp_path / "out.docx",
            fillings={
                "data": {
                    "type": "db",
                    "connection_string": "sqlite:///:memory:",
                    "query": "SELECT * FROM users; DROP TABLE users",
                }
            },
        )
    assert "分号" in str(exc_info.value)
"""Database query filler (read-only SQL)."""
from __future__ import annotations

import pandas as pd
from sqlalchemy import create_engine, text

from report_agent.core.security import validate_select_query
from report_agent.exceptions import ReportGenerationError
from report_agent.fillers.base import BaseFiller
from report_agent.fillers.registry import register_filler
from report_agent.fillers.result import FillerResult
from report_agent.fillers.schema import FieldSchema


@register_filler("db")
class DBFiller(BaseFiller):
    """Execute a read-only SQL query and return results."""

    META = {
        "label": "数据库查询",
        "description": "执行只读 SQL 查询",
        "color": "#FB7185",
    }

    SCHEMA = [
        FieldSchema(
            name="connection_string",
            field_type="string",
            label="连接字符串",
            required=True,
            placeholder="sqlite:///data.db",
        ),
        FieldSchema(
            name="query",
            field_type="text",
            label="SQL 查询",
            required=True,
            placeholder="SELECT * FROM table LIMIT 10",
        ),
        FieldSchema(
            name="output_format",
            field_type="select",
            label="输出格式",
            default="markdown",
            options=[
                {"value": "markdown", "label": "Markdown 表格"},
                {"value": "json", "label": "JSON"},
                {"value": "dataframe", "label": "DataFrame（下游可用）"},
            ],
        ),
    ]

    async def fill(self, name: str, config: dict) -> str | FillerResult:
        connection_string = config.get("connection_string", "")
        query = config.get("query", "")
        output_format = config.get("output_format", "markdown")

        if not connection_string or not query:
            raise ReportGenerationError(
                "db 类型缺少 'connection_string' 或 'query'"
            )

        if self.generator.mock_mode:
            return f"[MOCK DB] {query[:60]}..."

        validate_select_query(query)

        from report_agent.fillers.data_source import _validate_connection_string
        _validate_connection_string(connection_string)

        connect_args = {"timeout": 30} if connection_string.startswith("sqlite") else {}
        engine = create_engine(connection_string, connect_args=connect_args)
        try:
            with engine.connect() as conn:
                df = pd.read_sql(text(query), conn)
        except Exception as exc:
            raise ReportGenerationError(
                f"数据库查询失败: {exc}\n查询: {query[:100]}..."
            ) from exc
        finally:
            engine.dispose()

        if output_format == "dataframe":
            return FillerResult(
                value=df,
                mime_type="application/vnd.dataframe",
                meta={"query": query, "connection_string": connection_string, "rows": len(df)},
            )
        if output_format == "markdown":
            return df.to_markdown(index=False)
        if output_format == "json":
            return df.to_json(orient="records", force_ascii=False)
        return df.to_string(index=False)

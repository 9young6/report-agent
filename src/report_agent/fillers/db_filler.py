"""Database query filler (read-only SQL)."""
from __future__ import annotations

import pandas as pd
from sqlalchemy import create_engine, text

from report_agent.core.security import validate_select_query
from report_agent.exceptions import ReportGenerationError
from report_agent.fillers.base import BaseFiller
from report_agent.fillers.registry import register_filler


@register_filler("db")
class DBFiller(BaseFiller):
    """Execute a read-only SQL query and return results."""

    async def fill(self, name: str, config: dict) -> str:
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

        engine = create_engine(connection_string, connect_args={"timeout": 30})
        try:
            with engine.connect() as conn:
                df = pd.read_sql(text(query), conn)
        except Exception as exc:
            raise ReportGenerationError(
                f"数据库查询失败: {exc}\n查询: {query[:100]}..."
            ) from exc
        finally:
            engine.dispose()

        if output_format == "markdown":
            return df.to_markdown(index=False)
        elif output_format == "json":
            return df.to_json(orient="records", force_ascii=False)
        else:
            return df.to_string(index=False)

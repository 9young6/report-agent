"""Table filler: render data sources as Markdown tables."""
from __future__ import annotations

from typing import Any

from report_agent.core.security import validate_select_query
from report_agent.exceptions import ReportGenerationError
from report_agent.fillers.base import BaseFiller
from report_agent.fillers.registry import register_filler


@register_filler("table")
class TableFiller(BaseFiller):
    """Load data and render it as a Markdown table."""

    async def fill(self, name: str, config: dict) -> str:
        source = config.get("source", "")
        source_type = config.get("source_type", "")
        columns = config.get("columns")  # optional list of column names
        max_rows = config.get("max_rows", 100)
        sql_query = config.get("sql_query", "")
        connection_string = config.get("connection_string", "")

        if self.generator.mock_mode:
            return f"[MOCK TABLE] {source or 'upstream'}"

        import pandas as pd
        from sqlalchemy import create_engine, text

        # Load data
        if source_type == "sql":
            if not connection_string:
                raise ReportGenerationError("table sql 类型缺少 'connection_string'")
            if not sql_query:
                raise ReportGenerationError("table sql 类型缺少 'sql_query'")
            validate_select_query(sql_query)
            engine = create_engine(connection_string)
            try:
                df = pd.read_sql(text(sql_query), engine)
            finally:
                engine.dispose()
        elif source:
            if source_type == "csv" or source.lower().endswith(".csv"):
                df = pd.read_csv(source)
            elif source_type in ("excel", "xlsx") or source.lower().endswith(
                (".xlsx", ".xls")
            ):
                df = pd.read_excel(source)
            else:
                df = pd.read_csv(source)
        elif name in self.generator._results:
            # upstream result — try to interpret as DataFrame or convert
            upstream = self.generator._results[name]
            if isinstance(upstream, pd.DataFrame):
                df = upstream
            else:
                df = pd.DataFrame(upstream)
        else:
            raise ReportGenerationError(
                "table 类型需要 'source'/'source_type' 配置或上游 DataFrame 结果"
            )

        if columns:
            available = set(df.columns)
            requested = set(columns)
            missing = requested - available
            if missing:
                raise ReportGenerationError(
                    f"table 请求的列不存在: {', '.join(sorted(missing))}\n"
                    f"可用列: {', '.join(df.columns)}"
                )
            df = df[columns]

        if max_rows is not None:
            df = df.head(max_rows)

        return self._dataframe_to_markdown(df)

    @staticmethod
    def _dataframe_to_markdown(df: Any) -> str:
        """Convert a pandas DataFrame to a Markdown table."""
        if df.empty:
            return "_(空表)_"

        headers = " | ".join(str(c) for c in df.columns)
        separator = " | ".join("---" for _ in df.columns)
        rows = []
        for _, row in df.iterrows():
            rows.append(" | ".join(str(v) for v in row.values))

        return "\n".join([headers, separator] + rows)

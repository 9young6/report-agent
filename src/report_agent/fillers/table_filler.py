"""Table filler: render data sources as Markdown tables."""
from __future__ import annotations

from typing import Any

from report_agent.exceptions import ReportGenerationError
from report_agent.fillers.base import BaseFiller
from report_agent.fillers.registry import register_filler
from report_agent.fillers.schema import FieldSchema


@register_filler("table")
class TableFiller(BaseFiller):
    """Load data and render it as a Markdown table."""

    META = {
        "label": "表格",
        "description": "将数据渲染为 Markdown 表格",
        "color": "#60A5FA",
    }

    SCHEMA = [
        FieldSchema(
            name="source",
            field_type="string",
            label="数据源",
            placeholder="data.csv 或 {% upstream_name %}",
        ),
        FieldSchema(
            name="source_type",
            field_type="select",
            label="数据源类型",
            default="csv",
            options=[
                {"value": "csv", "label": "CSV"},
                {"value": "excel", "label": "Excel"},
                {"value": "sql", "label": "SQL"},
                {"value": "ref", "label": "引用上游占位符"},
            ],
        ),
        FieldSchema(
            name="columns",
            field_type="list",
            label="筛选列",
            description="只显示指定列（留空显示全部）",
        ),
        FieldSchema(
            name="max_rows",
            field_type="number",
            label="最大行数",
            default=100,
        ),
        FieldSchema(
            name="connection_string",
            field_type="string",
            label="连接字符串",
            placeholder="SQL 数据源时使用",
        ),
        FieldSchema(
            name="sql_query",
            field_type="text",
            label="SQL 查询",
            placeholder="SELECT * FROM table",
        ),
    ]

    async def fill(self, name: str, config: dict) -> str:
        columns = config.get("columns")
        max_rows = config.get("max_rows", 100)

        if self.generator.mock_mode:
            return f"[MOCK TABLE] {config.get('source', 'upstream')}"

        import pandas as pd

        df = self.resolve_data_source(config, name)
        if df is None:
            raise ReportGenerationError(
                "table 类型需要 'source' 配置或上游 DataFrame 结果"
            )
        if not isinstance(df, pd.DataFrame):
            raise ReportGenerationError(
                f"table 需要 DataFrame，但得到 {type(df).__name__}"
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

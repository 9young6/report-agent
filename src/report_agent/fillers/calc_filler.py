"""Calculation filler with optional LLM post-processing."""
from __future__ import annotations

from typing import Any

from report_agent.clients.llm_client import LLMClient
from report_agent.core.calc import safe_eval
from report_agent.exceptions import ReportGenerationError
from report_agent.fillers.base import BaseFiller
from report_agent.fillers.registry import register_filler
from report_agent.fillers.schema import FieldSchema


@register_filler("calc")
class CalcFiller(BaseFiller):
    """Evaluate a safe expression over a DataFrame or upstream inputs."""

    META = {
        "label": "计算",
        "description": "执行安全表达式计算",
        "color": "#FBBF24",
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
            name="expression",
            field_type="text",
            label="计算表达式",
            required=True,
            placeholder="df['amount'].sum()",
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
        source = config.get("source", "")
        source_type = config.get("source_type", "")
        expression = config.get("expression", "")
        post = config.get("post_process")

        if not expression:
            raise ReportGenerationError("calc 类型缺少必填字段 'expression'")

        if self.generator.mock_mode:
            result = f"[MOCK CALC] {expression}"
            if post:
                result = await self._post_process(result, post)
            return result

        import pandas as pd

        local_ns: dict[str, Any] = {
            "pd": pd,
            "sum": sum,
            "len": len,
            "max": max,
            "min": min,
            "abs": abs,
            "round": round,
        }

        df = self.resolve_data_source(config, name)
        if df is not None:
            if not isinstance(df, pd.DataFrame):
                raise ReportGenerationError(
                    f"calc 需要 DataFrame，但得到 {type(df).__name__}"
                )
            local_ns["df"] = df

        for key, value in self.generator._results.items():
            if hasattr(value, "value"):
                local_ns[key] = value.value
            else:
                local_ns[key] = value

        try:
            result = safe_eval(expression, local_ns)
        except Exception as exc:
            raise ReportGenerationError(
                f"计算表达式执行失败: '{expression}'\n"
                f"可用变量: {list(local_ns.keys())}\n"
                f"错误: {exc}"
            ) from exc

        result_str = str(result)
        if post:
            result_str = await self._post_process(result_str, post)
        return result_str

    async def _post_process(self, text: str, post: dict) -> str:
        system = post.get("system_prompt", "")
        async with LLMClient(
            base_url=self.generator.llm_endpoint,
            api_key=self.generator.llm_api_key,
            model=self.generator.llm_model,
            mock_mode=self.generator.mock_mode,
        ) as client:
            return await client.chat(text, system=system)

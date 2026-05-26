"""Calculation filler with optional LLM post-processing."""
from __future__ import annotations

from typing import Any

from report_agent.clients.llm_client import LLMClient
from report_agent.core.calc import safe_eval
from report_agent.core.security import validate_select_query
from report_agent.exceptions import ReportGenerationError
from report_agent.fillers.base import BaseFiller
from report_agent.fillers.registry import register_filler


@register_filler("calc")
class CalcFiller(BaseFiller):
    """Evaluate a safe expression over a DataFrame or upstream inputs."""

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
        from sqlalchemy import create_engine

        local_ns: dict[str, Any] = {
            "pd": pd,
            "sum": sum,
            "len": len,
            "max": max,
            "min": min,
            "abs": abs,
            "round": round,
        }

        if source:
            if source_type == "csv" or source.lower().endswith(".csv"):
                df = pd.read_csv(source)
            elif source_type in ("excel", "xlsx") or source.lower().endswith(
                (".xlsx", ".xls")
            ):
                df = pd.read_excel(source)
            elif source_type == "sql":
                connection_string = config.get("connection_string", "")
                query = config.get("sql_query", "")
                if not connection_string:
                    raise ReportGenerationError("sql 类型缺少 'connection_string'")
                if query:
                    validate_select_query(query)
                engine = create_engine(connection_string)
                try:
                    df = pd.read_sql(query, engine)
                finally:
                    engine.dispose()
            else:
                df = pd.read_csv(source)
            local_ns["df"] = df

        for key, value in self.generator._results.items():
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
        prompt = f"{system}\n\n{text}" if system else text
        async with LLMClient(
            base_url=self.generator.llm_endpoint,
            api_key=self.generator.llm_api_key,
            model=self.generator.llm_model,
            mock_mode=self.generator.mock_mode,
        ) as client:
            return await client.chat(prompt, system=system)

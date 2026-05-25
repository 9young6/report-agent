"""Calculation node supporting CSV, Excel, and SQL sources."""

from __future__ import annotations

from typing import Any

import pandas as pd
from sqlalchemy import create_engine

from report_agent.core.calc import safe_eval
from report_agent.core.registry import register_node
from report_agent.nodes.base import BaseNode


@register_node("calc")
class CalcNode(BaseNode):
    """Evaluate a Python expression over a DataFrame or upstream inputs."""

    async def execute(self, inputs: dict[str, Any]) -> dict[str, Any]:
        source = self.config.get("source", "")
        expression = self.config.get("expression", "")
        source_type = self.config.get("source_type", "")

        # Auto-detect source_type if not provided
        if not source_type:
            if self.config.get("connection_string"):
                source_type = "sql"
            elif source.lower().endswith(".csv"):
                source_type = "csv"
            elif source.lower().endswith((".xlsx", ".xls")):
                source_type = "excel"

        df = None
        if source_type == "csv" and source:
            df = pd.read_csv(source)
        elif source_type == "excel" and source:
            df = pd.read_excel(source)
        elif source_type == "sql":
            connection_string = self.config.get("connection_string", "")
            query = self.config.get("query", "")
            engine = create_engine(connection_string)
            df = pd.read_sql(query, engine)

        # Build local namespace
        local_ns: dict[str, Any] = {
            "pd": pd,
            "sum": sum,
            "len": len,
            "max": max,
            "min": min,
            "abs": abs,
            "round": round,
        }

        if df is not None:
            local_ns["df"] = df

        # Flatten upstream inputs to their "result" values
        for node_id, output in inputs.items():
            if isinstance(output, dict) and "result" in output:
                local_ns[node_id] = output["result"]
            else:
                local_ns[node_id] = output

        result = safe_eval(expression, local_ns)
        return {"result": result}

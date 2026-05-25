"""Condition / branching node."""

from __future__ import annotations

from typing import Any

from report_agent.core.registry import register_node
from report_agent.nodes.base import BaseNode


@register_node("condition")
class ConditionNode(BaseNode):
    """Evaluate a boolean expression against upstream inputs."""

    async def execute(self, inputs: dict[str, Any]) -> dict[str, Any]:
        expression = self.config.get("expression", "")

        # Build local namespace from upstream inputs
        local_ns: dict[str, Any] = {}
        for node_id, output in inputs.items():
            if isinstance(output, dict) and "result" in output:
                local_ns[node_id] = output["result"]
            else:
                local_ns[node_id] = output

        allowed_builtins = {
            "True": True,
            "False": False,
            "None": None,
        }

        result = eval(expression, {"__builtins__": allowed_builtins}, local_ns)
        return {"result": bool(result)}

"""Merge node that combines upstream results with a Jinja2 template."""

from __future__ import annotations

from typing import Any

from jinja2 import Template

from report_agent.core.registry import register_node
from report_agent.nodes.base import BaseNode


@register_node("merge")
class MergeNode(BaseNode):
    """Merge multiple upstream results into a single string."""

    async def execute(self, inputs: dict[str, Any]) -> dict[str, Any]:
        template_str = self.config.get("template", "{{ inputs | join(', ') }}")

        # Build context from upstream inputs (flatten to "result" values)
        context: dict[str, Any] = {}
        input_values: list[Any] = []
        for node_id, output in inputs.items():
            if isinstance(output, dict) and "result" in output:
                context[node_id] = output["result"]
                input_values.append(output["result"])
            else:
                context[node_id] = output
                input_values.append(output)

        context["inputs"] = input_values

        rendered = Template(template_str).render(context)
        return {"result": rendered}

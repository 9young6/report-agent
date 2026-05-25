"""LLM generation node."""

from __future__ import annotations

from typing import Any

from jinja2 import Template

from report_agent.clients.llm_client import LLMClient
from report_agent.core.registry import register_node
from report_agent.nodes.base import BaseNode


@register_node("llm")
class LLMNode(BaseNode):
    """Generate text using an LLM with a Jinja2 prompt template."""

    async def execute(self, inputs: dict[str, Any]) -> dict[str, Any]:
        endpoint = self.config.get("endpoint", "http://localhost:8000/v1")
        api_key = self.config.get("api_key", "")
        model = self.config.get("model")
        temperature = self.config.get("temperature", 0.7)
        max_tokens = self.config.get("max_tokens", 2048)
        system = self.config.get("system")
        prompt_template = self.config.get("prompt_template", "")

        # Build context from upstream inputs (flatten to "result" values)
        context: dict[str, Any] = {}
        for node_id, output in inputs.items():
            if isinstance(output, dict) and "result" in output:
                context[node_id] = output["result"]
            else:
                context[node_id] = output

        prompt = Template(prompt_template).render(context)

        async with LLMClient(
            base_url=endpoint,
            api_key=api_key,
            model=model,
        ) as client:
            generated = await client.chat(
                prompt=prompt,
                system=system,
                temperature=temperature,
                max_tokens=max_tokens,
            )

        return {"result": generated}

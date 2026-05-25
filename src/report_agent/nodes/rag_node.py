"""RAG retrieval node."""

from __future__ import annotations

from typing import Any

from report_agent.clients.ragflow_client import RAGFlowClient
from report_agent.core.registry import register_node
from report_agent.nodes.base import BaseNode


@register_node("rag")
class RAGNode(BaseNode):
    """Retrieve relevant chunks from a RAGFlow dataset."""

    async def execute(self, inputs: dict[str, Any]) -> dict[str, Any]:
        query = self.config.get("query", "")
        if not query:
            # Use upstream result as query string
            for upstream_output in inputs.values():
                if isinstance(upstream_output, dict) and "result" in upstream_output:
                    query = str(upstream_output["result"])
                    break

        endpoint = self.config.get("endpoint", "")
        api_key = self.config.get("api_key", "")
        dataset_id = self.config.get("dataset_id", "")
        top_k = self.config.get("top_k", 5)

        async with RAGFlowClient(base_url=endpoint, api_key=api_key) as client:
            chunks = await client.retrieve(
                query=query,
                dataset_id=dataset_id,
                top_k=top_k,
            )

        lines = []
        for chunk in chunks:
            score = chunk.get("score", 0.0)
            content = chunk.get("content", "")
            lines.append(f"[相似度 {score:.2f}] {content}")

        result_text = "\n\n".join(lines)
        return {"result": result_text, "chunks": chunks}

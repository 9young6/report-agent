"""RAG retrieval filler with optional LLM post-processing."""
from __future__ import annotations

from report_agent.clients.llm_client import LLMClient
from report_agent.clients.ragflow_client import RAGFlowClient
from report_agent.exceptions import ReportGenerationError
from report_agent.fillers.base import BaseFiller
from report_agent.fillers.registry import register_filler


@register_filler("rag")
class RAGFiller(BaseFiller):
    """Retrieve relevant chunks from RAGFlow."""

    async def fill(self, name: str, config: dict) -> str:
        query = config.get("query", "")
        dataset_id = config.get("dataset_id", "")
        top_k = config.get("top_k", 5)
        post = config.get("post_process")

        if self.generator.mock_mode:
            result = f"[MOCK RAG] query='{query}' dataset='{dataset_id}'"
            if post:
                result = await self._post_process(result, post)
            return result

        try:
            async with RAGFlowClient(
                base_url=self.generator.ragflow_endpoint,
                api_key=self.generator.ragflow_api_key,
                api_path=self.generator.ragflow_api_path,
            ) as client:
                chunks = await client.retrieve(
                    query=query,
                    dataset_id=dataset_id,
                    top_k=top_k,
                )
        except Exception as exc:
            raise ReportGenerationError(
                f"RAGFlow 检索失败 ({self.generator.ragflow_endpoint}"
                f"{self.generator.ragflow_api_path}): {exc}\n"
                f"请检查: 1) RAGFlow 服务是否已启动; "
                f"2) API 路径是否正确 (常见路径: /api/retrieval, /api/conversation)"
            ) from exc

        lines = []
        for chunk in chunks:
            score = chunk.get("score", 0.0)
            content = chunk.get("content", "")
            lines.append(f"[相似度 {score:.2f}] {content}")
        result = "\n\n".join(lines)

        if post:
            result = await self._post_process(result, post)
        return result

    async def _post_process(self, text: str, post: dict) -> str:
        from report_agent.core.presets import build_contextual_prompt

        system = post.get("system_prompt", "")
        # Inject template context if available
        ctx = post.get("_context", {})
        if ctx and system:
            system = build_contextual_prompt(
                system,
                before_context=ctx.get("before", ""),
                after_context=ctx.get("after", ""),
            )
        prompt = f"{system}\n\n{text}" if system else text
        async with LLMClient(
            base_url=self.generator.llm_endpoint,
            api_key=self.generator.llm_api_key,
            model=self.generator.llm_model,
            mock_mode=self.generator.mock_mode,
        ) as client:
            return await client.chat(prompt, system=system)

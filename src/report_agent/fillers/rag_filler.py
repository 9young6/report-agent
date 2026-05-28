"""RAG retrieval filler using RAGFlow HTTP API."""
from __future__ import annotations

from typing import Any

import httpx

from report_agent.clients.llm_client import LLMClient
from report_agent.exceptions import ReportGenerationError
from report_agent.fillers.base import BaseFiller
from report_agent.fillers.registry import register_filler
from report_agent.fillers.schema import FieldSchema


@register_filler("rag")
class RAGFiller(BaseFiller):
    """Retrieve relevant chunks from RAGFlow via HTTP API."""

    META = {
        "label": "RAG 检索",
        "description": "从 RAGFlow 检索相关知识",
        "color": "#F472B6",
    }

    SCHEMA = [
        FieldSchema(
            name="query",
            field_type="text",
            label="查询问题",
            required=True,
        ),
        FieldSchema(
            name="dataset_id",
            field_type="string",
            label="数据集 ID",
            required=True,
        ),
        FieldSchema(
            name="top_k",
            field_type="number",
            label="返回条数",
            default=5,
        ),
        FieldSchema(
            name="rerank_id",
            field_type="string",
            label="Rerank 模型",
            placeholder="例如 BAAI/bge-reranker-v2-m3",
        ),
    ]

    async def fill(self, name: str, config: dict) -> str:
        query = config.get("query", "")
        dataset_id = config.get("dataset_id", "")
        top_k = config.get("top_k", 5)
        rerank_id = config.get("rerank_id", None)
        post = config.get("post_process")

        if self.generator.mock_mode:
            result = f"[MOCK RAG] query='{query}' dataset='{dataset_id}'"
            if post:
                result = await self._post_process(result, post)
            return result

        endpoint = self.generator.ragflow_endpoint
        api_key = self.generator.ragflow_api_key

        if not endpoint or not api_key:
            raise ReportGenerationError(
                "RAGFlow 检索缺少配置: ragflow_endpoint 和 ragflow_api_key 必须设置"
            )

        url = f"{endpoint}/api/v1/datasets/{dataset_id}/search"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload: dict[str, Any] = {
            "question": query,
            "top_k": top_k,
        }
        if rerank_id:
            payload["rerank_id"] = rerank_id

        try:
            async with httpx.AsyncClient(timeout=60) as client:
                resp = await client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPStatusError as exc:
            raise ReportGenerationError(
                f"RAGFlow 检索请求失败 ({exc.response.status_code}): {exc.response.text[:200]}"
            ) from exc
        except Exception as exc:
            raise ReportGenerationError(
                f"RAGFlow 检索失败 ({endpoint}): {exc}\n"
                f"请检查: 1) RAGFlow 服务是否已启动; "
                f"2) api_key 和 base_url 是否正确"
            ) from exc

        if data.get("code") != 0:
            raise ReportGenerationError(
                f"RAGFlow 检索返回错误: {data.get('message', '未知错误')}"
            )

        chunks = data.get("data", {}).get("chunks", [])

        lines = []
        for chunk in chunks:
            content = chunk.get("content_with_weight") or chunk.get("content", "")
            similarity = chunk.get("similarity")
            if similarity is not None:
                lines.append(f"[相似度 {similarity:.2f}] {content}")
            else:
                lines.append(content)
        result = "\n\n".join(lines)

        if post:
            result = await self._post_process(result, post)
        return result

    async def _post_process(self, text: str, post: dict) -> str:
        from report_agent.core.presets import build_contextual_prompt

        system = post.get("system_prompt", "")
        ctx = post.get("_context", {})
        if ctx and system:
            system = build_contextual_prompt(
                system,
                before_context=ctx.get("before", ""),
                after_context=ctx.get("after", ""),
            )
        async with LLMClient(
            base_url=self.generator.llm_endpoint,
            api_key=self.generator.llm_api_key,
            model=self.generator.llm_model,
            mock_mode=self.generator.mock_mode,
        ) as client:
            return await client.chat(text, system=system)

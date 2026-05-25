"""Async RAGFlow API client."""
from __future__ import annotations

from typing import Any, Optional

import httpx


class RAGFlowClient:
    """Minimal async client for RAGFlow retrieval API."""

    def __init__(
        self,
        base_url: str,
        api_key: str = "",
        timeout: float = 30.0,
        api_path: str = "/api/retrieval",
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.api_path = api_path
        self._client: Optional[httpx.AsyncClient] = None

    def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            headers: dict[str, str] = {"Content-Type": "application/json"}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers=headers,
                timeout=self.timeout,
            )
        return self._client

    async def retrieve(
        self,
        query: str,
        dataset_id: str,
        top_k: int = 5,
        **kwargs: Any,
    ) -> list[dict[str, Any]]:
        """Retrieve relevant chunks from RAGFlow.

        Returns list of chunks, each with at least 'content' and 'score'.
        """
        payload = {
            "dataset_id": dataset_id,
            "question": query,
            "top_k": top_k,
            **kwargs,
        }
        client = self._get_client()
        response = await client.post(self.api_path, json=payload)
        response.raise_for_status()
        data = response.json()
        # Adapt to common RAGFlow response shapes
        if "data" in data and isinstance(data["data"], dict):
            return data["data"].get("chunks", [])
        if "data" in data and isinstance(data["data"], list):
            return data["data"]
        return data.get("chunks", [])

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def __aenter__(self) -> RAGFlowClient:
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.close()

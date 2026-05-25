from __future__ import annotations

import httpx
import pytest
import respx

from report_agent.clients.ragflow_client import RAGFlowClient


@respx.mock
async def test_retrieve_success():
    url = "https://ragflow.example.com/api/retrieval"
    route = respx.post(url).mock(
        return_value=httpx.Response(
            200,
            json={
                "data": {
                    "chunks": [
                        {"content": "chunk one", "score": 0.95},
                        {"content": "chunk two", "score": 0.87},
                    ]
                }
            },
        )
    )

    client = RAGFlowClient(base_url="https://ragflow.example.com", api_key="test-key")
    result = await client.retrieve(query="test query", dataset_id="ds-123", top_k=5)

    assert len(result) == 2
    assert result[0]["content"] == "chunk one"
    assert result[0]["score"] == 0.95
    assert result[1]["content"] == "chunk two"
    assert result[1]["score"] == 0.87
    assert route.called

    request = route.calls.last.request
    assert request.headers["Content-Type"] == "application/json"
    assert request.headers["Authorization"] == "Bearer test-key"

    import json

    payload = json.loads(request.content)
    assert payload["dataset_id"] == "ds-123"
    assert payload["question"] == "test query"
    assert payload["top_k"] == 5

    await client.close()


@respx.mock
async def test_retrieve_empty_result():
    url = "https://ragflow.example.com/api/retrieval"
    route = respx.post(url).mock(
        return_value=httpx.Response(
            200,
            json={"data": {"chunks": []}},
        )
    )

    client = RAGFlowClient(base_url="https://ragflow.example.com")
    result = await client.retrieve(query="unknown", dataset_id="ds-456")

    assert result == []
    assert route.called
    await client.close()


@respx.mock
async def test_retrieve_http_error():
    url = "https://ragflow.example.com/api/retrieval"
    respx.post(url).mock(return_value=httpx.Response(500, text="Internal Server Error"))

    client = RAGFlowClient(base_url="https://ragflow.example.com", api_key="test-key")
    with pytest.raises(httpx.HTTPStatusError):
        await client.retrieve(query="fail", dataset_id="ds-789")

    await client.close()

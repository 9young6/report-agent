from __future__ import annotations

import httpx
import pytest
import respx

from report_agent.clients.llm_client import LLMClient


@respx.mock
async def test_chat_completion_success():
    url = "https://api.example.com/v1/chat/completions"
    route = respx.post(url).mock(
        return_value=httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"role": "assistant", "content": "Hello world"}}
                ]
            },
        )
    )

    client = LLMClient(base_url="https://api.example.com/v1")
    result = await client.chat("Say hello", temperature=0.5)

    assert result == "Hello world"
    assert route.called
    request_body = route.calls.last.request.content
    import json

    payload = json.loads(request_body)
    assert payload["temperature"] == 0.5
    assert payload["max_tokens"] == 2048
    await client.close()


@respx.mock
async def test_chat_completion_with_system_prompt():
    url = "https://api.example.com/v1/chat/completions"
    route = respx.post(url).mock(
        return_value=httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"role": "assistant", "content": "Done"}}
                ]
            },
        )
    )

    client = LLMClient(base_url="https://api.example.com/v1")
    result = await client.chat("Do it", system="You are a tester")

    assert result == "Done"
    assert route.called
    import json

    payload = json.loads(route.calls.last.request.content)
    assert any(
        msg["role"] == "system" and msg["content"] == "You are a tester"
        for msg in payload["messages"]
    )
    await client.close()


@respx.mock
async def test_chat_completion_with_model():
    url = "https://api.example.com/v1/chat/completions"
    route = respx.post(url).mock(
        return_value=httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"role": "assistant", "content": "Model OK"}}
                ]
            },
        )
    )

    client = LLMClient(
        base_url="https://api.example.com/v1", model="gpt-test-model"
    )
    result = await client.chat("Hi")

    assert result == "Model OK"
    assert route.called
    import json

    payload = json.loads(route.calls.last.request.content)
    assert payload["model"] == "gpt-test-model"
    await client.close()


@respx.mock
async def test_chat_completion_http_error():
    url = "https://api.example.com/v1/chat/completions"
    respx.post(url).mock(return_value=httpx.Response(500, text="Internal Server Error"))

    client = LLMClient(base_url="https://api.example.com/v1")
    with pytest.raises(httpx.HTTPStatusError):
        await client.chat("This will fail")

    await client.close()

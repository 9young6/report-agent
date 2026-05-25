"""Tests for LLMClient."""
from __future__ import annotations

import pytest
import respx
from httpx import Response

from report_agent.clients.llm_client import LLMClient


@respx.mock
@pytest.mark.asyncio
async def test_chat_completion_success():
    route = respx.post("http://fake-llm/v1/chat/completions").mock(
        return_value=Response(
            200,
            json={"choices": [{"message": {"content": "Hello world"}}]},
        )
    )

    client = LLMClient(base_url="http://fake-llm/v1", api_key="fake")
    result = await client.chat("Say hi", temperature=0.5)
    assert result == "Hello world"
    assert route.called
    body = route.calls[0].request.read().decode()
    assert '"temperature":0.5' in body


@respx.mock
@pytest.mark.asyncio
async def test_chat_completion_with_system_prompt():
    route = respx.post("http://fake-llm/v1/chat/completions").mock(
        return_value=Response(200, json={"choices": [{"message": {"content": "OK"}}]})
    )

    client = LLMClient(base_url="http://fake-llm/v1", api_key="fake")
    result = await client.chat("Test", system="You are a calculator")
    assert result == "OK"
    body = route.calls[0].request.read().decode()
    assert "You are a calculator" in body


@respx.mock
@pytest.mark.asyncio
async def test_chat_completion_http_error():
    respx.post("http://fake-llm/v1/chat/completions").mock(
        return_value=Response(500, text="Internal Server Error")
    )

    client = LLMClient(base_url="http://fake-llm/v1", api_key="fake")
    with pytest.raises(Exception):
        await client.chat("Test")


@pytest.mark.asyncio
async def test_mock_mode_returns_placeholder():
    """mock_mode should return a fake response without HTTP call."""
    client = LLMClient(
        base_url="http://fake-llm/v1",
        api_key="fake",
        mock_mode=True,
    )
    result = await client.chat("Hello", system="Be helpful")
    assert "[MOCK]" in result
    assert "Hello" in result

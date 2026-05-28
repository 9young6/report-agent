"""Tests for Settings API."""
from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from report_agent.api.server import app


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.mark.asyncio
async def test_get_settings_default(client):
    resp = await client.get("/api/settings")
    assert resp.status_code == 200
    data = resp.json()
    assert "llm" in data
    assert "ragflow" in data
    assert "output" in data
    assert isinstance(data["mock_mode"], bool)


@pytest.mark.asyncio
async def test_update_settings(client):
    payload = {
        "llm": {"endpoint": "http://localhost:8000/v1", "model": "gpt-4"},
        "mock_mode": True,
    }
    resp = await client.put("/api/settings", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["llm"]["model"] == "gpt-4"
    assert data["mock_mode"] is True

    # Verify persistence
    resp2 = await client.get("/api/settings")
    assert resp2.json()["llm"]["model"] == "gpt-4"

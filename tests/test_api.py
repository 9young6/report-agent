"""Tests for FastAPI service layer."""
from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from report_agent.api.app_factory import create_app, resolve_frontend_dist
from report_agent.api.server import app
from report_agent.core.workbench_store import WorkbenchStore


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.mark.asyncio
async def test_create_app_exposes_provided_workbench(tmp_path):
    bench = WorkbenchStore(
        db_path=tmp_path / "workbench.sqlite3",
        workspace_dir=tmp_path,
    )
    app = create_app(workbench=bench)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/settings")
        updated = await client.put("/api/settings", json={"mock_mode": True})

    assert response.status_code == 200
    assert updated.status_code == 200
    assert updated.json()["mock_mode"] is True
    assert app.state.workbench is bench
    assert bench.get_settings()["mock_mode"] is True


def test_resolve_frontend_dist_defaults_to_repo_frontend_dist():
    resolved = resolve_frontend_dist()
    assert resolved.as_posix().endswith("/frontend/dist")


@pytest.mark.asyncio
async def test_create_app_serves_frontend_dist(tmp_path):
    dist_dir = tmp_path / "frontend-dist"
    assets_dir = dist_dir / "assets"
    assets_dir.mkdir(parents=True)
    (dist_dir / "index.html").write_text(
        "<!doctype html><html><body><div id='app'></div></body></html>",
        encoding="utf-8",
    )
    (assets_dir / "app.js").write_text("console.log('ok')", encoding="utf-8")

    frontend_app = create_app(frontend_dist=dist_dir)

    transport = ASGITransport(app=frontend_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        root = await client.get("/")
        asset = await client.get("/assets/app.js")
        settings = await client.get("/api/settings")
        templates = await client.get("/templates")
        spa = await client.get("/editor", headers={"accept": "text/html"})
        health = await client.get("/health")

    assert root.status_code == 200
    assert "id='app'" in root.text
    assert asset.status_code == 200
    assert settings.status_code == 200
    assert templates.status_code == 200
    assert "id='app'" in spa.text
    assert health.status_code == 200


@pytest.mark.asyncio
async def test_create_app_does_not_serve_spa_for_api_miss(tmp_path):
    dist_dir = tmp_path / "frontend-dist"
    dist_dir.mkdir(parents=True)
    (dist_dir / "index.html").write_text(
        "<!doctype html><html><body><div id='app'></div></body></html>",
        encoding="utf-8",
    )

    frontend_app = create_app(frontend_dist=dist_dir)

    transport = ASGITransport(app=frontend_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        api_miss = await client.get("/api/does-not-exist")
        non_html_nav = await client.get(
            "/does-not-exist",
            headers={"accept": "application/json"},
        )
        html_nav = await client.get("/editor", headers={"accept": "text/html"})

    assert api_miss.status_code == 404
    assert api_miss.headers["content-type"].startswith("application/json")
    assert "id='app'" not in api_miss.text

    assert non_html_nav.status_code == 404
    assert non_html_nav.headers["content-type"].startswith("application/json")

    assert html_nav.status_code == 200
    assert "id='app'" in html_nav.text


@pytest.mark.asyncio
async def test_health(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "fillers" in data
    assert "llm" in data["fillers"]


@pytest.mark.asyncio
async def test_list_fillers(client):
    resp = await client.get("/fillers")
    assert resp.status_code == 200
    data = resp.json()
    assert "llm" in data["fillers"]
    assert "rag" in data["fillers"]
    assert "table" in data["fillers"]
    assert "image" in data["fillers"]


@pytest.mark.asyncio
async def test_generate_mock(client, tmp_path):
    output = tmp_path / "out.docx"
    payload = {
        "template": "Hello {% name %}!",
        "fillings": {
            "name": {"type": "llm", "prompt": "Name"},
        },
        "output_path": str(output),
        "config": {"mock_mode": True},
        "dry_run": True,
    }
    resp = await client.post("/generate", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert "[MOCK LLM]" in data["rendered"]
    assert data["dry_run"] is True


@pytest.mark.asyncio
async def test_generate_markdown_authoring_mock(client, tmp_path):
    output = tmp_path / "out.docx"
    payload = {
        "template": (
            "# Report\n\n"
            "{% summary %}\n\n"
            "```report-agent\n"
            "type: llm\n"
            'prompt: "Write summary"\n'
            "```\n"
        ),
        "fillings": {},
        "output_path": str(output),
        "config": {"mock_mode": True},
        "dry_run": True,
    }
    resp = await client.post("/generate", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert "[MOCK LLM]" in data["rendered"]
    assert "```report-agent" not in data["rendered"]


@pytest.mark.asyncio
async def test_generate_missing_placeholder(client, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    output = tmp_path / "out.docx"
    payload = {
        "template": "Hello {% name %}!",
        "fillings": {},
        "output_path": str(output),
        "config": {"mock_mode": True},
    }
    resp = await client.post("/generate", json=payload)
    assert resp.status_code == 400
    data = resp.json()
    assert "缺少配置" in data["detail"]


@pytest.mark.asyncio
async def test_compile_template_endpoint(client):
    payload = {
        "template": (
            "# Report\n\n"
            "{% summary type=\"llm\" prompt=\"inline\" %}\n\n"
            "```report-agent\n"
            'prompt: "block"\n'
            "```\n"
        )
    }
    resp = await client.post("/templates/compile", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["compiled_template"].strip() == "# Report\n\n{% summary %}"
    assert data["compiled_fillings"]["summary"]["prompt"] == "block"
    assert data["bindings"]["summary"]["block"] is not None
    assert data["diagnostics"] == []


@pytest.mark.asyncio
async def test_compile_template_uses_config_path(client, monkeypatch):
    from report_agent.services import template_service

    seen_configs = []

    def fake_get_generator(config=None):
        seen_configs.append(config)
        return object()

    monkeypatch.setattr(template_service, "get_generator", fake_get_generator)

    payload = {
        "template": (
            "# Report\n\n"
            "{% summary type=\"llm\" prompt=\"inline\" %}\n\n"
            "```report-agent\n"
            'prompt: "block"\n'
            "```\n"
        ),
        "config": {"mock_mode": True},
    }

    resp = await client.post("/templates/compile", json=payload)
    assert resp.status_code == 200
    assert seen_configs == [{"mock_mode": True}]

    data = resp.json()
    assert data["compiled_template"].strip() == "# Report\n\n{% summary %}"
    assert data["compiled_fillings"]["summary"]["prompt"] == "block"
    assert data["bindings"]["summary"]["block"] is not None
    assert data["diagnostics"] == []


@pytest.mark.asyncio
async def test_batch_mock(client, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    payload = {
        "template": "Report for {% item %}",
        "fillings": {
            "item": {"type": "llm", "prompt": "Item: {{item}}"},
        },
        "params": {"item": ["Q1", "Q2"]},
        "output_pattern": "report_{{item}}.docx",
        "output_dir": str(tmp_path),
        "config": {"mock_mode": True},
    }
    resp = await client.post("/batch", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["outputs"]) == 2
    assert (tmp_path / "report_Q1.docx").exists()
    assert (tmp_path / "report_Q2.docx").exists()


@pytest.mark.asyncio
async def test_batch_missing_param(client):
    payload = {
        "template": "{% x %}",
        "fillings": {"x": {"type": "llm", "prompt": "{{missing}}"}},
        "params": {"name": ["A"]},
        "output_pattern": "{{name}}.docx",
    }
    resp = await client.post("/batch", json=payload)
    assert resp.status_code == 400
    data = resp.json()
    assert "missing" in data["detail"]


@pytest.mark.asyncio
async def test_analyze_template_mock(client):
    payload = {
        "template": (
            "# Report\n\n"
            "## Overview\n\n"
            "This is a very long paragraph that should be detected as needing a placeholder "
            "because it contains a lot of content that looks like it should be generated by AI.\n\n"
            "- list item\n"
        ),
        "config": {"mock_mode": True},
    }
    resp = await client.post("/templates/analyze", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert "{% auto_para_0 %}" in data["template"]
    assert "auto_para_0" in data["fillings"]
    assert data["fillings"]["auto_para_0"]["type"] == "llm"


@pytest.mark.asyncio
async def test_import_template_no_analyze(client):
    from io import BytesIO

    content = b"# Hello\n\nWorld"
    resp = await client.post(
        "/import-template",
        data={"auto_analyze": "false"},
        files={"file": ("test.md", BytesIO(content), "text/markdown")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["template"] == "# Hello\n\nWorld"
    assert data["fillings"] == {}


@pytest.mark.asyncio
async def test_import_template_auto_analyze_mock(client):
    from io import BytesIO

    content = (
        b"# Report\n\n"
        b"## Section\n\n"
        b"This is a very long paragraph that should be detected as content to be generated "
        b"by the AI because it is quite lengthy and detailed.\n"
    )
    resp = await client.post(
        "/import-template",
        data={"auto_analyze": "true", "config": '{"mock_mode": true}'},
        files={"file": ("test.md", BytesIO(content), "text/markdown")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "{% auto_para_0 %}" in data["template"]
    assert "auto_para_0" in data["fillings"]


@pytest.mark.asyncio
async def test_templates_crud(client):
    # Create via workbench
    create_payload = {
        "name": "crud_test",
        "markdown_source": "# T\n\n{% p %}",
        "fillings": {"p": {"type": "llm"}},
    }
    resp = await client.post("/templates", json=create_payload)
    assert resp.status_code == 201
    template_id = resp.json()["id"]

    # List
    resp = await client.get("/templates")
    assert resp.status_code == 200
    list_data = resp.json()
    assert any(t["id"] == template_id for t in list_data["templates"])

    # Load
    resp = await client.get(f"/templates/{template_id}")
    assert resp.status_code == 200
    load_data = resp.json()
    assert load_data["markdown_source"] == "# T\n\n{% p %}"

    # Delete
    resp = await client.delete(f"/templates/{template_id}")
    assert resp.status_code == 200
    del_data = resp.json()
    assert del_data["status"] == "deleted"

    # Load after delete → 404
    resp = await client.get(f"/templates/{template_id}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_templates_load_workbench_template(client):
    create_payload = {
        "name": "authoring_template",
        "markdown_source": '{% summary type="llm" prompt="from-template" %}',
        "fillings": {"summary": {"type": "llm", "prompt": "my-prompt"}},
    }
    resp = await client.post("/templates", json=create_payload)
    assert resp.status_code == 201
    template_id = resp.json()["id"]

    try:
        resp = await client.get(f"/templates/{template_id}")
        assert resp.status_code == 200
        load_data = resp.json()
        assert load_data["markdown_source"] == '{% summary type="llm" prompt="from-template" %}'
        assert load_data["fillings"]["summary"]["prompt"] == "my-prompt"
    finally:
        await client.delete(f"/templates/{template_id}")


@pytest.mark.asyncio
async def test_get_template_rejects_non_numeric_ref(client):
    resp = await client.get("/templates/not-a-number")
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_delete_template_rejects_non_numeric_ref(client):
    resp = await client.delete("/templates/not-a-number")
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_generate_500_error(client, tmp_path, monkeypatch):
    """Simulate an unexpected internal error and verify 500 response."""
    monkeypatch.chdir(tmp_path)
    from report_agent import generator as gen_mod

    async def _broken_generate(*args, **kwargs):
        raise RuntimeError("simulated internal error")

    monkeypatch.setattr(gen_mod.ReportGenerator, "generate", _broken_generate)

    output = tmp_path / "out.docx"
    payload = {
        "template": "Hello {% name %}!",
        "fillings": {"name": {"type": "llm", "prompt": "Name"}},
        "output_path": str(output),
    }
    resp = await client.post("/generate", json=payload)
    assert resp.status_code == 500
    data = resp.json()
    # Detail should be sanitized (not leak internal error)
    assert data["detail"] == "Internal server error"
    assert "simulated" not in data["detail"]


@pytest.mark.asyncio
async def test_api_analyze_endpoint(client):
    payload = {
        "template": "# Report\n\nThis is a very long paragraph that should be detected as content to be generated by the AI because it is quite lengthy and detailed.\n",
        "config": {"mock_mode": True},
    }
    resp = await client.post("/api/analyze", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert "template" in data
    assert "fillings" in data


@pytest.mark.asyncio
async def test_api_compile_endpoint(client):
    payload = {
        "template": '{% summary type="llm" prompt="Write summary" %}\n',
    }
    resp = await client.post("/api/compile", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["compiled_template"].strip() == "{% summary %}"


@pytest.mark.asyncio
async def test_retry_run(client, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    # Create a template
    create_payload = {
        "name": "retry_test",
        "markdown_source": "# Report\n\n{% summary %}",
        "fillings": {"summary": {"type": "llm", "prompt": "Write summary"}},
    }
    resp = await client.post("/templates", json=create_payload)
    assert resp.status_code == 201
    template_id = resp.json()["id"]

    # Run it in dry_run mode
    run_payload = {
        "mode": "dry_run",
        "template_id": template_id,
        "input_params": {},
        "config": {"mock_mode": True},
    }
    resp = await client.post("/runs", json=run_payload)
    assert resp.status_code == 201
    run_id = resp.json()["id"]
    assert resp.json()["status"] == "succeeded"

    # Retry
    resp = await client.post(f"/runs/{run_id}/retry")
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "succeeded"
    assert data["id"] != run_id  # new run



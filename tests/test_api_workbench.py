"""Tests for the single-user workbench resource APIs."""
from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from report_agent.api.app_factory import create_app
from report_agent.core.workbench_store import WorkbenchStore


@pytest.fixture
def workbench(tmp_path):
    bench = WorkbenchStore(
        db_path=tmp_path / "workbench.sqlite3",
        workspace_dir=tmp_path,
    )
    return bench


@pytest.fixture
async def client(workbench):
    app = create_app(workbench=workbench)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.mark.asyncio
async def test_templates_resource_crud(client):
    payload = {
        "name": "Quarterly Report",
        "markdown_source": "# {{company}}\n\n{% summary %}",
        "fillings": {
            "summary": {"type": "llm", "prompt": "Summarize {{company}}"},
        },
        "example_params": {"company": "Acme"},
        "note": "single-user template",
    }

    created = await client.post("/templates", json=payload)
    assert created.status_code == 201
    template = created.json()
    assert template["id"] > 0
    assert template["revision"] == 1
    assert template["markdown_source"] == payload["markdown_source"]

    fetched = await client.get(f"/templates/{template['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["name"] == "Quarterly Report"

    listed = await client.get("/templates")
    assert listed.status_code == 200
    assert any(item.get("id") == template["id"] for item in listed.json()["templates"])

    updated = await client.put(
        f"/templates/{template['id']}",
        json={**payload, "note": "updated note"},
    )
    assert updated.status_code == 200
    assert updated.json()["revision"] == 2
    assert updated.json()["note"] == "updated note"

    deleted = await client.delete(f"/templates/{template['id']}")
    assert deleted.status_code == 200
    assert deleted.json()["status"] == "deleted"

    missing = await client.get(f"/templates/{template['id']}")
    assert missing.status_code == 404


@pytest.mark.asyncio
async def test_profiles_crud_and_output_path_validation(client):
    output_profile = {
        "name": "Default Output",
        "type": "output",
        "config": {"output_dir": "reports/generated"},
    }
    created = await client.post("/profiles", json=output_profile)
    assert created.status_code == 201
    output_data = created.json()
    assert output_data["type"] == "output"
    assert output_data["config"]["output_dir"] == "reports/generated"

    llm_profile = {
        "name": "Mock LLM",
        "type": "llm",
        "config": {"mock_mode": True, "llm_model": "qwen-test"},
    }
    llm_created = await client.post("/profiles", json=llm_profile)
    assert llm_created.status_code == 201
    llm_data = llm_created.json()

    listed = await client.get("/profiles")
    assert listed.status_code == 200
    profile_ids = {item["id"] for item in listed.json()["profiles"]}
    assert output_data["id"] in profile_ids
    assert llm_data["id"] in profile_ids

    updated = await client.put(
        f"/profiles/{llm_data['id']}",
        json={
            "name": "Mock LLM",
            "type": "llm",
            "config": {"mock_mode": True, "llm_model": "qwen-updated"},
        },
    )
    assert updated.status_code == 200
    assert updated.json()["config"]["llm_model"] == "qwen-updated"

    invalid = await client.post(
        "/profiles",
        json={
            "name": "Unsafe Output",
            "type": "output",
            "config": {"output_dir": "C:/unsafe"},
        },
    )
    assert invalid.status_code == 400

    deleted = await client.delete(f"/profiles/{output_data['id']}")
    assert deleted.status_code == 200


@pytest.mark.asyncio
async def test_runs_dry_run_and_generate_persist_snapshots(client, workbench):
    template = (
        await client.post(
            "/templates",
            json={
                "name": "Run Template",
                "markdown_source": "# {{company}}\n\n{% summary %}",
                "fillings": {
                    "summary": {"type": "llm", "prompt": "Write about {{company}}"},
                },
                "example_params": {"company": "Acme"},
                "note": "saved template",
            },
        )
    ).json()

    llm_profile = (
        await client.post(
            "/profiles",
            json={
                "name": "Mock LLM",
                "type": "llm",
                "config": {"mock_mode": True},
            },
        )
    ).json()
    output_profile = (
        await client.post(
            "/profiles",
            json={
                "name": "Output",
                "type": "output",
                "config": {"output_dir": "reports/exports"},
            },
        )
    ).json()

    dry_run = await client.post(
        "/runs",
        json={
            "mode": "dry_run",
            "template_id": template["id"],
            "profile_ids": [llm_profile["id"]],
            "input_params": {"company": "Acme"},
        },
    )
    assert dry_run.status_code == 201
    dry_data = dry_run.json()
    assert dry_data["status"] == "succeeded"
    assert dry_data["mode"] == "dry_run"
    assert dry_data["output_relpath"] is None
    assert "Acme" in dry_data["rendered_markdown"]
    assert "[MOCK LLM]" in dry_data["rendered_markdown"]
    assert dry_data["template_snapshot"]["id"] == template["id"]
    assert dry_data["profile_snapshot"][0]["id"] == llm_profile["id"]

    generated = await client.post(
        "/runs",
        json={
            "mode": "generate",
            "template_id": template["id"],
            "profile_ids": [llm_profile["id"], output_profile["id"]],
            "input_params": {"company": "Globex"},
        },
    )
    assert generated.status_code == 201
    run_data = generated.json()
    assert run_data["status"] == "succeeded"
    assert run_data["output_relpath"].endswith(".docx")
    assert not run_data["output_relpath"].startswith("/")
    assert (workbench.workspace_dir / run_data["output_relpath"]).exists()

    listed = await client.get("/runs")
    assert listed.status_code == 200
    run_ids = {item["id"] for item in listed.json()["runs"]}
    assert dry_data["id"] in run_ids
    assert run_data["id"] in run_ids

    fetched = await client.get(f"/runs/{run_data['id']}")
    assert fetched.status_code == 200
    fetched_data = fetched.json()
    assert fetched_data["template_snapshot"]["name"] == "Run Template"
    assert any(item["type"] == "output" for item in fetched_data["profile_snapshot"])


@pytest.mark.asyncio
async def test_runs_accept_inline_draft_template_for_dry_run(client):
    llm_profile = (
        await client.post(
            "/profiles",
            json={
                "name": "Mock LLM",
                "type": "llm",
                "config": {"mock_mode": True},
            },
        )
    ).json()

    response = await client.post(
        "/runs",
        json={
            "mode": "dry_run",
            "template": {
                "name": "Draft Template",
                "markdown_source": "# {{company}}\n\n{% summary %}",
                "fillings": {
                    "summary": {"type": "llm", "prompt": "Draft for {{company}}"},
                },
                "example_params": {"company": "Initrode"},
                "note": "draft execution",
            },
            "profile_ids": [llm_profile["id"]],
            "input_params": {"company": "Initrode"},
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["template_id"] is None
    assert data["template_snapshot"]["name"] == "Draft Template"
    assert "Initrode" in data["rendered_markdown"]


@pytest.mark.asyncio
async def test_runs_use_request_config_as_profile_fallback(client):
    response = await client.post(
        "/runs",
        json={
            "mode": "dry_run",
            "template": {
                "name": "Fallback Config Draft",
                "markdown_source": "# {{company}}\n\n{% summary %}",
                "fillings": {
                    "summary": {"type": "llm", "prompt": "Draft for {{company}}"},
                },
                "example_params": {"company": "Acme"},
                "note": "uses request config fallback",
            },
            "profile_ids": [],
            "input_params": {"company": "Acme"},
            "config": {"mock_mode": True, "llm_model": "qwen-test"},
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "succeeded"
    assert "[MOCK LLM]" in data["rendered_markdown"]
    assert data["profile_snapshot"] == []


@pytest.mark.asyncio
async def test_runs_reject_unconfigured_saved_template(client):
    template = (
        await client.post(
            "/templates",
            json={
                "name": "Incomplete Template",
                "markdown_source": "# {{company}}\n\n{% summary %}",
                "fillings": {
                    "summary": {"type": None},
                },
                "example_params": {"company": "Acme"},
                "note": "saved but not configured",
            },
        )
    ).json()

    llm_profile = (
        await client.post(
            "/profiles",
            json={
                "name": "Mock LLM",
                "type": "llm",
                "config": {"mock_mode": True},
            },
        )
    ).json()

    response = await client.post(
        "/runs",
        json={
            "mode": "dry_run",
            "template_id": template["id"],
            "profile_ids": [llm_profile["id"]],
            "input_params": {"company": "Acme"},
        },
    )

    assert response.status_code == 400
    assert "missing a filler type" in response.json()["detail"]
    assert "summary" in response.json()["detail"]


@pytest.mark.asyncio
async def test_runs_reject_high_risk_inline_values(client):
    llm_profile = (
        await client.post(
            "/profiles",
            json={
                "name": "Mock LLM",
                "type": "llm",
                "config": {"mock_mode": True},
            },
        )
    ).json()

    response = await client.post(
        "/runs",
        json={
            "mode": "dry_run",
            "template": {
                "name": "Unsafe Draft",
                "markdown_source": "{% users %}",
                "fillings": {
                    "users": {
                        "type": "db",
                        "query": "SELECT 1",
                        "connection_string": "sqlite:///unsafe.db",
                    },
                },
                "example_params": {},
                "note": "",
            },
            "profile_ids": [llm_profile["id"]],
            "input_params": {},
        },
    )
    assert response.status_code == 400
    assert "profile" in response.json()["detail"]


@pytest.mark.asyncio
async def test_template_alias_endpoints_compile_and_analyze(client):
    compiled = await client.post(
        "/templates/compile",
        json={
            "template": (
                "# Report\n\n"
                "{% summary type=\"llm\" prompt=\"inline\" %}\n\n"
                "```report-agent\n"
                'prompt: "block"\n'
                "```\n"
            )
        },
    )
    assert compiled.status_code == 200
    compiled_data = compiled.json()
    assert compiled_data["compiled_template"].strip() == "# Report\n\n{% summary %}"
    assert compiled_data["compiled_fillings"]["summary"]["prompt"] == "block"

    analyzed = await client.post(
        "/templates/analyze",
        json={
            "template": (
                "# Report\n\n"
                "This is a very long paragraph that should be turned into a generated section "
                "because it contains substantial descriptive text and no concrete values.\n"
            ),
            "config": {"mock_mode": True},
        },
    )
    assert analyzed.status_code == 200
    analyzed_data = analyzed.json()
    assert analyzed_data["fillings"]


@pytest.mark.asyncio
async def test_workbench_sync_persists_draft_and_returns_canonical_state(client):
    payload = {
        "draft": {
            "name": "Workbench Draft",
            "markdown_source": "# Report\n\n{% summary %}\n",
            "fillings": {
                "summary": {"type": "llm", "prompt": "Summarize the report."},
            },
            "example_params": {"company": "Acme"},
            "note": "draft note",
        },
        "settings": {
            "mock_mode": True,
            "output": {"output_dir": "reports/generated"},
        },
    }

    response = await client.patch("/api/workbench/sync", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert data["draft"]["name"] == "Workbench Draft"
    assert data["draft"]["fillings"]["summary"]["type"] == "llm"
    assert data["draft"]["dirty"] is False
    assert data["validation"] is None

    saved_templates = await client.get("/templates")
    assert saved_templates.status_code == 200
    assert any(item["name"] == "Workbench Draft" for item in saved_templates.json()["templates"])


@pytest.mark.asyncio
async def test_validate_endpoint_reports_compile_and_generation_preconditions(client):
    response = await client.post(
        "/api/validate",
        json={
            "mode": "generate",
            "template": {
                "name": "Broken Draft",
                "markdown_source": "# Report\n\n{% summary %}\n",
                "fillings": {
                    "summary": {"type": None},
                },
                "example_params": {},
                "note": None,
            },
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["ok"] is False
    assert any(check["code"] == "missing-filler-type" for check in data["checks"])
    assert any(check["code"] == "missing-output-dir" for check in data["checks"])
    assert data["summary"]["output_dir_required"] is True


@pytest.mark.asyncio
async def test_validate_endpoint_exposes_compile_diagnostic_locations(client):
    response = await client.post(
        "/api/validate",
        json={
            "mode": "dry_run",
            "template": {
                "name": "Compile Draft",
                "markdown_source": "# Report\n\n{% summary type=\"llm\" prompt=\"inline\" extra=\"unused\" %}\n",
                "fillings": {},
                "example_params": {},
                "note": None,
            },
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert any(check["scope"] == "compile" for check in data["checks"])
    assert data["bindings"]["summary"]["placeholder"] is not None


@pytest.mark.asyncio
async def test_analyze_suggestions_endpoint_returns_excerpt_and_positions(client):
    response = await client.post(
        "/api/analyze/suggestions",
        json={
            "template": (
                "# Report\n\n"
                "This is a long paragraph that should become a suggestion because it is descriptive, "
                "lengthy, and not structured as a placeholder already.\n"
            ),
            "config": {"mock_mode": True},
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data["suggestions"]) == 1
    suggestion = data["suggestions"][0]
    assert suggestion["excerpt"]
    assert suggestion["location"]["line"] >= 1


@pytest.mark.asyncio
async def test_analyze_suggestions_endpoint_returns_empty_list_when_no_candidates(client):
    response = await client.post(
        "/api/analyze/suggestions",
        json={"template": "# Report\n\nShort text.\n", "config": {"mock_mode": True}},
    )

    assert response.status_code == 200
    assert response.json() == {"suggestions": []}


@pytest.mark.asyncio
async def test_import_template_strips_utf8_bom(client):
    markdown = "# 标题\n\n这里是正文。".encode("utf-8-sig")

    response = await client.post(
        "/import-template",
        files={"file": ("bom-template.md", markdown, "text/markdown")},
        data={"auto_analyze": "false"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["template"] == "# 标题\n\n这里是正文。"
    assert data["fillings"] == {}


@pytest.mark.asyncio
async def test_import_template_accepts_gb18030_markdown(client):
    markdown = "# 季度报告\n\n适配中文编码导入。".encode("gb18030")

    response = await client.post(
        "/import-template",
        files={"file": ("gbk-template.md", markdown, "text/markdown")},
        data={"auto_analyze": "false"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["template"] == "# 季度报告\n\n适配中文编码导入。"
    assert data["fillings"] == {}

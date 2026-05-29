# Single-App Startup Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a single-command development startup flow and a single-service runtime mode for the report workbench without turning the project into a heavy multi-system architecture.

**Architecture:** Introduce a FastAPI app factory with app-scoped dependencies and optional static frontend serving. Keep the existing React/Vite toolchain, but make the frontend default to same-origin runtime URLs so the built UI can be served directly by FastAPI without rewriting every resource route to `/api/*` in this pass.

**Tech Stack:** Python 3.10, FastAPI, Click, Uvicorn, SQLite, pytest, React, Vite, Node test runner

---

Workspace note: `src/report_agent/api/server.py` is already modified in the current worktree. Before editing it, inspect the current diff and merge carefully. Do not overwrite unrelated local changes.

### Task 1: App Factory And App-Scoped Dependencies

**Files:**
- Create: `src/report_agent/api/app_factory.py`
- Modify: `src/report_agent/api/server.py`
- Modify: `src/report_agent/services/deps.py`
- Modify: `tests/test_api.py`
- Modify: `tests/test_api_workbench.py`

**Step 1: Write the failing test**

Add a new app-factory test and switch the workbench fixture to stop monkeypatching module globals.

```python
# tests/test_api.py
from report_agent.api.app_factory import create_app
from report_agent.core.workbench_store import WorkbenchStore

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

    assert response.status_code == 200
    assert app.state.workbench is bench
```

```python
# tests/test_api_workbench.py
from report_agent.api.app_factory import create_app

@pytest.fixture
async def client(workbench):
    app = create_app(workbench=workbench)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_api.py::test_create_app_exposes_provided_workbench tests/test_api_workbench.py::test_templates_resource_crud -v`

Expected: FAIL with `ImportError` for `report_agent.api.app_factory` or dependency lookup still bound to module globals.

**Step 3: Write minimal implementation**

Create the app factory and move dependency resolution to `app.state`.

```python
# src/report_agent/services/deps.py
from fastapi import Request

from report_agent.core.template_compiler import TemplateCompiler
from report_agent.core.workbench_store import WorkbenchStore


def get_workbench(request: Request) -> WorkbenchStore:
    return request.app.state.workbench


def get_compiler(request: Request) -> TemplateCompiler:
    return request.app.state.compiler
```

```python
# src/report_agent/api/app_factory.py
from pathlib import Path

from fastapi import FastAPI

from report_agent.core.template_compiler import TemplateCompiler
from report_agent.core.workbench_store import WorkbenchStore


def create_app(
    *,
    workbench: WorkbenchStore | None = None,
    compiler: TemplateCompiler | None = None,
) -> FastAPI:
    app = FastAPI(title="Report Agent API", version="0.5.0")
    app.state.workbench = workbench or WorkbenchStore()
    app.state.compiler = compiler or TemplateCompiler()

    from report_agent.api.server import register_routes
    register_routes(app)
    return app
```

```python
# src/report_agent/api/server.py
from report_agent.api.app_factory import create_app


def register_routes(app: FastAPI) -> None:
    ...


app = create_app()
```

Keep the route surface unchanged in this task. Do not try to solve static serving or CLI here.

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_api.py::test_create_app_exposes_provided_workbench tests/test_api_workbench.py::test_templates_resource_crud -v`

Expected: PASS for both tests.

**Step 5: Commit**

```bash
git add src/report_agent/api/app_factory.py src/report_agent/api/server.py src/report_agent/services/deps.py tests/test_api.py tests/test_api_workbench.py
git commit -m "refactor: add app factory and app-scoped dependencies"
```

### Task 2: Static Frontend Serving And Same-Origin Runtime Defaults

**Files:**
- Modify: `src/report_agent/api/app_factory.py`
- Modify: `src/report_agent/api/server.py`
- Modify: `frontend/src/config/runtime.js`
- Modify: `frontend/tests/runtime-config.test.js`
- Modify: `tests/test_api.py`

**Step 1: Write the failing test**

Add one backend static-serving test and tighten the frontend runtime-config expectation.

```python
# tests/test_api.py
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

    app = create_app(frontend_dist=dist_dir)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        root = await client.get("/")
        asset = await client.get("/assets/app.js")
        health = await client.get("/health")

    assert root.status_code == 200
    assert "id='app'" in root.text
    assert asset.status_code == 200
    assert health.status_code == 200
```

```javascript
// frontend/tests/runtime-config.test.js
test('resolveApiBaseUrl falls back to same-origin runtime paths', () => {
  assert.equal(resolveApiBaseUrl({}), '');
  assert.equal(
    resolveApiBaseUrl({ VITE_API_BASE_URL: 'http://127.0.0.1:8001' }),
    'http://127.0.0.1:8001',
  );
});
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_api.py::test_create_app_serves_frontend_dist -v`

Expected: FAIL because `create_app()` does not accept `frontend_dist` yet or `/` returns 404.

Run: `cd frontend && node --test tests/runtime-config.test.js`

Expected: FAIL because the fallback is still `'/api'`.

**Step 3: Write minimal implementation**

Mount the built frontend only when a dist directory is present, and switch the frontend runtime fallback to same-origin empty prefix.

```python
# src/report_agent/api/app_factory.py
from fastapi.staticfiles import StaticFiles


def create_app(
    *,
    workbench: WorkbenchStore | None = None,
    compiler: TemplateCompiler | None = None,
    frontend_dist: Path | None = None,
) -> FastAPI:
    app = FastAPI(title="Report Agent API", version="0.5.0")
    app.state.workbench = workbench or WorkbenchStore()
    app.state.compiler = compiler or TemplateCompiler()

    from report_agent.api.server import register_routes
    register_routes(app)

    dist_dir = frontend_dist or (Path.cwd() / "frontend" / "dist")
    if dist_dir.exists() and (dist_dir / "index.html").exists():
        app.mount("/", StaticFiles(directory=dist_dir, html=True), name="frontend")

    return app
```

```javascript
// frontend/src/config/runtime.js
export function resolveApiBaseUrl(env = {}) {
  return env.VITE_API_BASE_URL || '';
}
```

Do not change the backend resource routes in this task. The point is to make the built frontend work against the existing same-origin paths:

- resource APIs keep using `/templates`, `/profiles`, `/runs`, `/fillers`, `/download`
- tool/settings APIs keep using explicit `/api/...` paths already present in the frontend clients

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_api.py::test_create_app_serves_frontend_dist -v`

Expected: PASS.

Run: `cd frontend && node --test tests/runtime-config.test.js`

Expected: PASS.

**Step 5: Commit**

```bash
git add src/report_agent/api/app_factory.py src/report_agent/api/server.py frontend/src/config/runtime.js frontend/tests/runtime-config.test.js tests/test_api.py
git commit -m "feat: serve built frontend from fastapi"
```

### Task 3: Add `report-agent dev` And A Testable Dev Runner

**Files:**
- Create: `src/report_agent/dev_runner.py`
- Modify: `src/report_agent/cli.py`
- Modify: `tests/test_cli.py`
- Create: `tests/test_dev_runner.py`

**Step 1: Write the failing test**

Add one CLI help test and one pure helper test so the process-launch logic is testable without actually spawning servers.

```python
# tests/test_cli.py
def test_cli_dev_help():
    runner = CliRunner()
    result = runner.invoke(main, ["dev", "--help"])
    assert result.exit_code == 0
    assert "--api-port" in result.output
    assert "--frontend-port" in result.output
```

```python
# tests/test_dev_runner.py
from report_agent.dev_runner import build_frontend_env


def test_build_frontend_env_sets_proxy_target():
    env = build_frontend_env(api_host="127.0.0.1", api_port=8011, base_env={"PATH": "X"})
    assert env["VITE_API_PROXY_TARGET"] == "http://127.0.0.1:8011"
    assert env["PATH"] == "X"
```

Add one delegation test so the CLI does not own process logic.

```python
# tests/test_cli.py
def test_cli_dev_delegates_to_runner(monkeypatch):
    called = {}

    def fake_run_dev_servers(**kwargs):
        called.update(kwargs)

    monkeypatch.setattr("report_agent.cli.run_dev_servers", fake_run_dev_servers)

    runner = CliRunner()
    result = runner.invoke(main, ["dev", "--api-port", "8011", "--frontend-port", "5174"])

    assert result.exit_code == 0
    assert called["api_port"] == 8011
    assert called["frontend_port"] == 5174
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_cli.py::test_cli_dev_help tests/test_cli.py::test_cli_dev_delegates_to_runner tests/test_dev_runner.py::test_build_frontend_env_sets_proxy_target -v`

Expected: FAIL because the `dev` command and `dev_runner` module do not exist yet.

**Step 3: Write minimal implementation**

Keep the runner small and cross-platform. Let the CLI parse arguments and delegate.

```python
# src/report_agent/dev_runner.py
import os
import shutil
import subprocess
import sys
from pathlib import Path


def build_frontend_env(*, api_host: str, api_port: int, base_env: dict[str, str] | None = None) -> dict[str, str]:
    env = dict(base_env or os.environ)
    env["VITE_API_PROXY_TARGET"] = f"http://{api_host}:{api_port}"
    return env


def run_dev_servers(
    *,
    api_host: str,
    api_port: int,
    frontend_host: str,
    frontend_port: int,
    repo_root: Path,
) -> None:
    npm_bin = shutil.which("npm")
    if npm_bin is None:
        raise click.ClickException("npm is required to run the frontend dev server.")

    backend_cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "report_agent.api.server:app",
        "--host",
        api_host,
        "--port",
        str(api_port),
        "--reload",
    ]
    frontend_cmd = [
        npm_bin,
        "run",
        "dev",
        "--",
        "--host",
        frontend_host,
        "--port",
        str(frontend_port),
    ]
    ...
```

```python
# src/report_agent/cli.py
from report_agent.dev_runner import run_dev_servers


@main.command()
@click.option("--api-host", default="127.0.0.1", help="Backend bind host")
@click.option("--api-port", default=8000, type=int, help="Backend bind port")
@click.option("--frontend-host", default="127.0.0.1", help="Frontend bind host")
@click.option("--frontend-port", default=5173, type=int, help="Frontend bind port")
def dev(api_host: str, api_port: int, frontend_host: str, frontend_port: int) -> None:
    """Start backend and frontend together for local development."""
    run_dev_servers(
        api_host=api_host,
        api_port=api_port,
        frontend_host=frontend_host,
        frontend_port=frontend_port,
        repo_root=Path(__file__).resolve().parents[2],
    )
```

Implementation notes:

- Prefix backend logs with `api` and frontend logs with `web` if you build a relay loop.
- If one subprocess exits, terminate the other one and return a non-zero exit code.
- Do not attempt silent port auto-fallback in this first pass.

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_cli.py::test_cli_dev_help tests/test_cli.py::test_cli_dev_delegates_to_runner tests/test_dev_runner.py::test_build_frontend_env_sets_proxy_target -v`

Expected: PASS.

**Step 5: Commit**

```bash
git add src/report_agent/dev_runner.py src/report_agent/cli.py tests/test_cli.py tests/test_dev_runner.py
git commit -m "feat: add single-command dev startup"
```

### Task 4: Thin Script Wrappers And Startup Documentation

**Files:**
- Modify: `start_server.ps1`
- Modify: `start_server.sh`
- Create: `start_dev.ps1`
- Create: `start_dev.sh`
- Modify: `README.md`
- Modify: `frontend/README.md`
- Create: `tests/test_startup_docs.py`

**Step 1: Write the failing test**

Use a small text-level test to pin the expected wrapper and docs behavior.

```python
# tests/test_startup_docs.py
from pathlib import Path


def test_start_scripts_delegate_to_cli():
    assert "report-agent serve" in Path("start_server.sh").read_text(encoding="utf-8")
    assert "report-agent serve" in Path("start_server.ps1").read_text(encoding="utf-8")
    assert "report-agent dev" in Path("start_dev.sh").read_text(encoding="utf-8")
    assert "report-agent dev" in Path("start_dev.ps1").read_text(encoding="utf-8")


def test_readmes_document_single_app_startup():
    root_readme = Path("README.md").read_text(encoding="utf-8")
    frontend_readme = Path("frontend/README.md").read_text(encoding="utf-8")

    assert "report-agent dev" in root_readme
    assert "report-agent serve" in root_readme
    assert "frontend/dist" in root_readme
    assert "report-agent dev" in frontend_readme
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_startup_docs.py -v`

Expected: FAIL because the dev scripts do not exist yet and the docs still describe separate manual startup.

**Step 3: Write minimal implementation**

Make the shell scripts wrappers only. Do not keep separate startup semantics in scripts.

```powershell
# start_server.ps1
param(
    [string]$Host = "127.0.0.1",
    [int]$Port = 8000
)

report-agent serve --host $Host --port $Port --reload
```

```bash
# start_server.sh
#!/bin/bash
set -e
report-agent serve --host 127.0.0.1 --port 8000 --reload
```

```powershell
# start_dev.ps1
param(
    [int]$ApiPort = 8000,
    [int]$FrontendPort = 5173
)

report-agent dev --api-port $ApiPort --frontend-port $FrontendPort
```

```bash
# start_dev.sh
#!/bin/bash
set -e
report-agent dev --api-port 8000 --frontend-port 5173
```

Update both README files to describe:

- `report-agent dev` as the default development entrypoint
- `npm run build` followed by `report-agent serve` for single-service runtime
- static frontend serving from `frontend/dist`
- the fact that Vite remains a dev-only concern

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_startup_docs.py -v`

Expected: PASS.

**Step 5: Commit**

```bash
git add start_server.ps1 start_server.sh start_dev.ps1 start_dev.sh README.md frontend/README.md tests/test_startup_docs.py
git commit -m "docs: document single-app startup flow"
```

### Final Verification

Run the targeted suites first:

```bash
pytest tests/test_api.py::test_create_app_exposes_provided_workbench tests/test_api.py::test_create_app_serves_frontend_dist tests/test_api_workbench.py::test_templates_resource_crud tests/test_cli.py::test_cli_dev_help tests/test_dev_runner.py::test_build_frontend_env_sets_proxy_target tests/test_startup_docs.py -v
```

Expected: PASS.

Run the full backend suite:

```bash
pytest tests/ -q
```

Expected: `127 passed` or higher if new tests were added.

Run the frontend checks:

```bash
cd frontend
node --test tests/*.test.js
npm run build
```

Expected:

- Node tests PASS
- Vite build completes successfully

Manual smoke verification:

1. Run `report-agent dev`.
2. Open the printed Vite URL.
3. Confirm the workbench loads and API calls succeed without manually setting `VITE_API_PROXY_TARGET`.
4. Run `npm run build` in `frontend/`.
5. Run `report-agent serve --host 127.0.0.1 --port 8000`.
6. Open `http://127.0.0.1:8000/`.
7. Confirm the built workbench is served by FastAPI and health/API endpoints still respond.

If any smoke step fails, fix the regression before moving on.

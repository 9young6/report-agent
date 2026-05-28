"""Helpers for running the backend and frontend dev servers together."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import click
import httpx


def build_frontend_env(
    *,
    api_host: str,
    api_port: int,
    base_env: dict[str, str] | None = None,
) -> dict[str, str]:
    env = dict(base_env or os.environ)
    env["VITE_API_PROXY_TARGET"] = f"http://{_resolve_api_target_host(api_host)}:{api_port}"
    return env


def _resolve_api_target_host(api_host: str) -> str:
    if api_host in {"0.0.0.0", "::"}:
        return "127.0.0.1"
    return api_host


def _start_process(command: list[str], *, cwd: Path, env: dict[str, str] | None = None) -> subprocess.Popen:
    return subprocess.Popen(
        command,
        cwd=str(cwd),
        env=env,
    )


def _wait_for_exit(processes: list[subprocess.Popen]) -> subprocess.Popen:
    while True:
        for proc in processes:
            if proc.poll() is not None:
                return proc
        time.sleep(0.1)


def _wait_for_backend_ready(
    process: subprocess.Popen,
    *,
    api_host: str,
    api_port: int,
    timeout_seconds: float = 10.0,
    poll_interval: float = 0.1,
) -> None:
    target_host = _resolve_api_target_host(api_host)
    deadline = time.monotonic() + timeout_seconds
    url = f"http://{target_host}:{api_port}/health"
    last_error = None

    while time.monotonic() < deadline:
        exit_code = process.poll()
        if exit_code is not None:
            raise click.ClickException(f"backend dev server exited with code {exit_code}.")

        try:
            response = httpx.get(url, timeout=1.0)
            if response.status_code == 200:
                return
            last_error = click.ClickException(
                f"backend dev server health check returned {response.status_code}."
            )
        except httpx.HTTPError as exc:
            last_error = exc

        time.sleep(poll_interval)

    raise click.ClickException(
        f"backend dev server did not become ready at {url} within {timeout_seconds:.1f}s."
    ) from last_error


def run_dev_servers(
    *,
    api_host: str,
    api_port: int,
    frontend_host: str,
    frontend_port: int,
    repo_root: Path,
) -> None:
    npm_bin = shutil.which("npm") or shutil.which("npm.cmd")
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
        "--strictPort",
    ]

    frontend_env = build_frontend_env(
        api_host=api_host,
        api_port=api_port,
        base_env=os.environ,
    )

    backend_proc = _start_process(backend_cmd, cwd=repo_root)
    frontend_proc = None
    try:
        _wait_for_backend_ready(
            backend_proc,
            api_host=api_host,
            api_port=api_port,
        )
        frontend_proc = _start_process(frontend_cmd, cwd=repo_root / "frontend", env=frontend_env)
        exited = _wait_for_exit([backend_proc, frontend_proc])
        exit_code = exited.wait()
        label = "backend" if exited is backend_proc else "frontend"
        if exit_code != 0:
            raise click.ClickException(f"{label} dev server exited with code {exit_code}.")
        raise click.ClickException(f"{label} dev server stopped unexpectedly.")
    except KeyboardInterrupt:
        pass
    finally:
        for proc in (frontend_proc, backend_proc):
            if proc is not None and proc.poll() is None:
                proc.terminate()
        for proc in (frontend_proc, backend_proc):
            if proc is not None:
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()

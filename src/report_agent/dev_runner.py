"""Helpers for running the backend and frontend dev servers together."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import click


def build_frontend_env(
    *,
    api_host: str,
    api_port: int,
    base_env: dict[str, str] | None = None,
) -> dict[str, str]:
    env = dict(base_env or os.environ)
    env["VITE_API_PROXY_TARGET"] = f"http://{api_host}:{api_port}"
    return env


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

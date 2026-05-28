"""Tests for the development runner helpers."""
from __future__ import annotations

from pathlib import Path

from report_agent.dev_runner import build_frontend_env, run_dev_servers


def test_build_frontend_env_sets_proxy_target():
    env = build_frontend_env(api_host="127.0.0.1", api_port=8011, base_env={"PATH": "X"})
    assert env["VITE_API_PROXY_TARGET"] == "http://127.0.0.1:8011"
    assert env["PATH"] == "X"


def test_build_frontend_env_normalizes_wildcard_bind_host():
    env = build_frontend_env(api_host="0.0.0.0", api_port=8011, base_env={})
    assert env["VITE_API_PROXY_TARGET"] == "http://127.0.0.1:8011"


def test_run_dev_servers_waits_for_backend_ready_before_starting_frontend(monkeypatch, tmp_path):
    events = []

    class FakeProcess:
        def __init__(self, name, poll_value=None):
            self.name = name
            self._poll_value = poll_value

        def wait(self, timeout=None):
            events.append(("wait", self.name, timeout))
            return 0

        def poll(self):
            return self._poll_value

        def terminate(self):
            events.append(("terminate", self.name))
            self._poll_value = 0

        def kill(self):
            events.append(("kill", self.name))
            self._poll_value = 0

    processes = [FakeProcess("api", poll_value=None), FakeProcess("web", poll_value=0)]

    def fake_start(command, *, cwd, env=None):
        proc = processes.pop(0)
        events.append(("start", proc.name))
        return proc

    def fake_wait_ready(process, *, api_host, api_port, timeout_seconds=10.0, poll_interval=0.1):
        events.append(("ready", process.name, api_host, api_port))

    monkeypatch.setattr("report_agent.dev_runner._start_process", fake_start)
    monkeypatch.setattr("report_agent.dev_runner._wait_for_backend_ready", fake_wait_ready)
    monkeypatch.setattr("report_agent.dev_runner._wait_for_exit", lambda procs: procs[1])
    monkeypatch.setattr("report_agent.dev_runner.shutil.which", lambda name: "npm.cmd")

    import click

    try:
        run_dev_servers(
            api_host="127.0.0.1",
            api_port=8000,
            frontend_host="127.0.0.1",
            frontend_port=5173,
            repo_root=Path(tmp_path),
        )
    except click.ClickException:
        pass
    else:
        raise AssertionError("Expected ClickException when a dev server exits.")

    assert events[:3] == [
        ("start", "api"),
        ("ready", "api", "127.0.0.1", 8000),
        ("start", "web"),
    ]


def test_run_dev_servers_terminates_other_process_when_one_exits(monkeypatch, tmp_path):
    events = []

    class FakeProcess:
        def __init__(self, name, poll_value=None):
            self.name = name
            self._poll_value = poll_value

        def wait(self, timeout=None):
            events.append(("wait", self.name, timeout))
            return 0

        def poll(self):
            return self._poll_value

        def terminate(self):
            events.append(("terminate", self.name))
            self._poll_value = 0

        def kill(self):
            events.append(("kill", self.name))
            self._poll_value = 0

    processes = [FakeProcess("api", poll_value=None), FakeProcess("web", poll_value=None)]

    def fake_start(command, *, cwd, env=None):
        proc = processes.pop(0)
        events.append(("start", proc.name, tuple(command), str(cwd), env is not None))
        return proc

    monkeypatch.setattr("report_agent.dev_runner._start_process", fake_start)
    monkeypatch.setattr("report_agent.dev_runner._wait_for_backend_ready", lambda process, **kwargs: None)
    monkeypatch.setattr("report_agent.dev_runner._wait_for_exit", lambda procs: procs[0])
    monkeypatch.setattr("report_agent.dev_runner.shutil.which", lambda name: "npm.cmd")

    import click

    try:
        run_dev_servers(
            api_host="127.0.0.1",
            api_port=8000,
            frontend_host="127.0.0.1",
            frontend_port=5173,
            repo_root=Path(tmp_path),
        )
    except click.ClickException as exc:
        assert "stopped unexpectedly" in str(exc)
    else:
        raise AssertionError("Expected ClickException when a dev server exits.")

    assert ("terminate", "web") in events


def test_run_dev_servers_raises_when_any_process_exits(monkeypatch, tmp_path):
    class FakeProcess:
        def __init__(self, name, exit_code):
            self.name = name
            self.exit_code = exit_code
            self.args = [name]

        def wait(self, timeout=None):
            return self.exit_code

        def poll(self):
            return self.exit_code

        def terminate(self):
            pass

        def kill(self):
            pass

    processes = [FakeProcess("api", 0), FakeProcess("web", None)]

    monkeypatch.setattr("report_agent.dev_runner._start_process", lambda command, cwd, env=None: processes.pop(0))
    monkeypatch.setattr("report_agent.dev_runner._wait_for_backend_ready", lambda process, **kwargs: None)
    monkeypatch.setattr("report_agent.dev_runner._wait_for_exit", lambda procs: procs[0])
    monkeypatch.setattr("report_agent.dev_runner.shutil.which", lambda name: "npm.cmd")

    import click

    try:
        run_dev_servers(
            api_host="127.0.0.1",
            api_port=8000,
            frontend_host="127.0.0.1",
            frontend_port=5173,
            repo_root=Path(tmp_path),
        )
    except click.ClickException as exc:
        assert "stopped" in str(exc)
    else:
        raise AssertionError("Expected ClickException when a dev server exits.")

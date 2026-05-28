"""Tests for the development runner helpers."""
from __future__ import annotations

import subprocess
from pathlib import Path

from report_agent.dev_runner import _start_process, build_frontend_env, run_dev_servers


def test_build_frontend_env_sets_proxy_target():
    env = build_frontend_env(api_host="127.0.0.1", api_port=8011, base_env={"PATH": "X"})
    assert env["VITE_API_PROXY_TARGET"] == "http://127.0.0.1:8011"
    assert env["PATH"] == "X"


def test_start_process_uses_isolated_process_group(monkeypatch, tmp_path):
    captured = {}

    def fake_popen(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs

        class DummyProcess:
            pid = 123

        return DummyProcess()

    monkeypatch.setattr(subprocess, "Popen", fake_popen)

    _start_process(["demo"], cwd=Path(tmp_path))

    kwargs = captured["kwargs"]
    if hasattr(subprocess, "CREATE_NEW_PROCESS_GROUP"):
        assert kwargs["creationflags"] & subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        assert kwargs["start_new_session"] is True


def test_build_frontend_env_normalizes_wildcard_bind_host():
    env = build_frontend_env(api_host="0.0.0.0", api_port=8011, base_env={})
    assert env["VITE_API_PROXY_TARGET"] == "http://127.0.0.1:8011"


def test_run_dev_servers_waits_for_backend_ready_before_starting_frontend(monkeypatch, tmp_path):
    events = []

    class FakeProcess:
        def __init__(self, name, pid, poll_value=None):
            self.name = name
            self.pid = pid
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

    processes = [FakeProcess("api", 101, poll_value=None), FakeProcess("web", 202, poll_value=0)]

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


def test_run_dev_servers_cleans_up_process_trees_when_one_exits(monkeypatch, tmp_path):
    events = []

    class FakeProcess:
        def __init__(self, name, pid, poll_value=None):
            self.name = name
            self.pid = pid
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

    processes = [FakeProcess("api", 101, poll_value=None), FakeProcess("web", 202, poll_value=None)]

    def fake_start(command, *, cwd, env=None):
        proc = processes.pop(0)
        events.append(("start", proc.name, tuple(command), str(cwd), env is not None))
        return proc

    def fake_cleanup(proc):
        events.append(("cleanup", proc.name, proc.pid))
        proc._poll_value = 0

    monkeypatch.setattr("report_agent.dev_runner._start_process", fake_start)
    monkeypatch.setattr("report_agent.dev_runner._wait_for_backend_ready", lambda process, **kwargs: None)
    monkeypatch.setattr("report_agent.dev_runner._wait_for_exit", lambda procs: procs[0])
    monkeypatch.setattr("report_agent.dev_runner._cleanup_process_tree", fake_cleanup)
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

    assert ("cleanup", "web", 202) in events
    assert ("cleanup", "api", 101) in events


def test_run_dev_servers_forces_tree_cleanup_after_timeout(monkeypatch, tmp_path):
    events = []

    class FakeProcess:
        def __init__(self, name, pid, exit_code=None):
            self.name = name
            self.pid = pid
            self.exit_code = exit_code
            self.args = [name]

        def wait(self, timeout=None):
            events.append(("wait", self.name, timeout))
            if timeout is not None:
                raise subprocess.TimeoutExpired(self.args, timeout)
            return self.exit_code or 0

        def poll(self):
            return self.exit_code

    processes = [FakeProcess("api", 101), FakeProcess("web", 202)]

    def fake_cleanup(process, *, force=False):
        events.append(("cleanup", process.name, force))
        if force:
            process.exit_code = -9

    monkeypatch.setattr("report_agent.dev_runner._start_process", lambda command, cwd, env=None: processes.pop(0))
    monkeypatch.setattr("report_agent.dev_runner._wait_for_backend_ready", lambda process, **kwargs: None)
    monkeypatch.setattr("report_agent.dev_runner._wait_for_exit", lambda procs: procs[0])
    monkeypatch.setattr("report_agent.dev_runner._cleanup_process_tree", fake_cleanup)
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

    assert ("cleanup", "web", False) in events
    assert ("cleanup", "web", True) in events
    assert ("cleanup", "api", False) in events
    assert ("cleanup", "api", True) in events


def test_run_dev_servers_raises_when_any_process_exits(monkeypatch, tmp_path):
    class FakeProcess:
        def __init__(self, name, pid, exit_code):
            self.name = name
            self.pid = pid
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

    processes = [FakeProcess("api", 101, 0), FakeProcess("web", 202, None)]

    monkeypatch.setattr("report_agent.dev_runner._start_process", lambda command, cwd, env=None: processes.pop(0))
    monkeypatch.setattr("report_agent.dev_runner._wait_for_backend_ready", lambda process, **kwargs: None)
    monkeypatch.setattr("report_agent.dev_runner._wait_for_exit", lambda procs: procs[0])
    monkeypatch.setattr("report_agent.dev_runner._cleanup_process_tree", lambda process, force=False: None)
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

# Dev Runner Process Tree Cleanup Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Make `report-agent dev` clean up backend and frontend process trees reliably so watcher child processes do not remain after exit.

**Architecture:** Keep the public CLI and `run_dev_servers()` flow unchanged. Add platform-aware process-group startup and tree cleanup helpers inside `src/report_agent/dev_runner.py`, then extend tests to assert the new cleanup path is used instead of only top-level `terminate()`.

**Tech Stack:** Python `subprocess`, Windows `taskkill`, POSIX process groups, pytest

---

### Task 1: Lock tree-cleanup behavior with tests

**Files:**
- Modify: `tests/test_dev_runner.py`

**Step 1: Write failing tests**

- Add a Windows-focused test asserting cleanup calls a dedicated tree-kill helper with both backend and frontend processes.
- Add a process-start test asserting `_start_process()` requests isolated process groups/session semantics.

**Step 2: Run tests to verify they fail**

Run: `PYTHONUTF8=1 pytest tests/test_dev_runner.py -v`

**Step 3: Commit**

```bash
git add tests/test_dev_runner.py
git commit -m "test: cover dev runner process tree cleanup"
```

### Task 2: Implement platform-aware process tree cleanup

**Files:**
- Modify: `src/report_agent/dev_runner.py`

**Step 1: Add minimal implementation**

- Update `_start_process()` to create a Windows process group and a POSIX session.
- Add a helper that kills a process tree on Windows via `taskkill /T /F /PID`.
- Add a POSIX helper that sends signals to the process group.
- Replace the current `terminate()/kill()` loop in `finally` with the new helper.

**Step 2: Run focused tests**

Run: `PYTHONUTF8=1 pytest tests/test_dev_runner.py -v`

**Step 3: Commit**

```bash
git add src/report_agent/dev_runner.py tests/test_dev_runner.py
git commit -m "fix: clean up dev server process trees"
```

### Task 3: Full verification

**Files:**
- Verify only

**Step 1: Run backend tests**

Run: `PYTHONUTF8=1 pytest tests/ -q`

**Step 2: Run frontend checks**

Run: `cd frontend && node --test tests/*.test.js && npm run lint && npm run build`

**Step 3: Inspect git status**

Run: `git status --short`

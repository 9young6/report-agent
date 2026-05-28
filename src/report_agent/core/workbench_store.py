"""SQLite-backed storage for single-user workbench resources."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from report_agent.core.utils import _utcnow
from report_agent.exceptions import ReportGenerationError


def _dump_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _load_json(value: str | None, default: Any) -> Any:
    if value in (None, ""):
        return default
    return json.loads(value)


class WorkbenchStore:
    """Persist templates, config profiles, and generation runs in SQLite."""

    def __init__(
        self,
        db_path: str | Path | None = None,
        workspace_dir: str | Path | None = None,
    ) -> None:
        self.workspace_dir = Path(workspace_dir or Path.cwd()).resolve()
        default_db = self.workspace_dir / "reports" / "workbench.sqlite3"
        self.db_path = Path(db_path or default_db).resolve()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS templates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    markdown_source TEXT NOT NULL,
                    fillings_json TEXT NOT NULL,
                    example_params_json TEXT NOT NULL,
                    note TEXT,
                    revision INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS config_profiles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    type TEXT NOT NULL,
                    config_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS generation_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    template_id INTEGER,
                    mode TEXT NOT NULL,
                    input_params_json TEXT NOT NULL,
                    template_snapshot_json TEXT NOT NULL,
                    profile_snapshot_json TEXT NOT NULL,
                    config_json TEXT NOT NULL DEFAULT '{}',
                    status TEXT NOT NULL,
                    rendered_markdown TEXT,
                    output_relpath TEXT,
                    error_summary TEXT,
                    step_logs_json TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    finished_at TEXT
                );

                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                """
            )
        # Migrate: add config_json column to generation_runs if missing.
        try:
            with self._connect() as conn:
                conn.execute(
                    "ALTER TABLE generation_runs ADD COLUMN config_json TEXT NOT NULL DEFAULT '{}'"
                )
        except sqlite3.OperationalError:
            pass  # column already exists

    def create_template(
        self,
        *,
        name: str,
        markdown_source: str,
        fillings: dict[str, dict[str, Any]],
        example_params: dict[str, Any],
        note: str | None,
    ) -> dict[str, Any]:
        now = _utcnow()
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO templates (
                    name, markdown_source, fillings_json, example_params_json,
                    note, revision, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    name,
                    markdown_source,
                    _dump_json(fillings),
                    _dump_json(example_params),
                    note,
                    1,
                    now,
                    now,
                ),
            )
            template_id = int(cursor.lastrowid)
        return self.get_template(template_id)

    def list_templates(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM templates ORDER BY updated_at DESC, id DESC"
            ).fetchall()
        return [self._row_to_template(row) for row in rows]

    def get_template(self, template_id: int) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM templates WHERE id = ?",
                (template_id,),
            ).fetchone()
        if row is None:
            raise ReportGenerationError(f"Template {template_id} not found.")
        return self._row_to_template(row)

    def update_template(
        self,
        template_id: int,
        *,
        name: str,
        markdown_source: str,
        fillings: dict[str, dict[str, Any]],
        example_params: dict[str, Any],
        note: str | None,
    ) -> dict[str, Any]:
        current = self.get_template(template_id)
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE templates
                SET name = ?, markdown_source = ?, fillings_json = ?,
                    example_params_json = ?, note = ?, revision = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    name,
                    markdown_source,
                    _dump_json(fillings),
                    _dump_json(example_params),
                    note,
                    current["revision"] + 1,
                    _utcnow(),
                    template_id,
                ),
            )
        return self.get_template(template_id)

    def delete_template(self, template_id: int) -> None:
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM templates WHERE id = ?", (template_id,))
            if cursor.rowcount == 0:
                raise ReportGenerationError(f"Template {template_id} not found.")

    def create_profile(
        self,
        *,
        name: str,
        profile_type: str,
        config: dict[str, Any],
    ) -> dict[str, Any]:
        now = _utcnow()
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO config_profiles (
                    name, type, config_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (name, profile_type, _dump_json(config), now, now),
            )
            profile_id = int(cursor.lastrowid)
        return self.get_profile(profile_id)

    def list_profiles(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM config_profiles ORDER BY updated_at DESC, id DESC"
            ).fetchall()
        return [self._row_to_profile(row) for row in rows]

    def get_profile(self, profile_id: int) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM config_profiles WHERE id = ?",
                (profile_id,),
            ).fetchone()
        if row is None:
            raise ReportGenerationError(f"Profile {profile_id} not found.")
        return self._row_to_profile(row)

    def update_profile(
        self,
        profile_id: int,
        *,
        name: str,
        profile_type: str,
        config: dict[str, Any],
    ) -> dict[str, Any]:
        self.get_profile(profile_id)
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE config_profiles
                SET name = ?, type = ?, config_json = ?, updated_at = ?
                WHERE id = ?
                """,
                (name, profile_type, _dump_json(config), _utcnow(), profile_id),
            )
        return self.get_profile(profile_id)

    def delete_profile(self, profile_id: int) -> None:
        with self._connect() as conn:
            cursor = conn.execute(
                "DELETE FROM config_profiles WHERE id = ?",
                (profile_id,),
            )
            if cursor.rowcount == 0:
                raise ReportGenerationError(f"Profile {profile_id} not found.")

    def create_run(
        self,
        *,
        template_id: int | None,
        mode: str,
        input_params: dict[str, Any],
        template_snapshot: dict[str, Any],
        profile_snapshot: list[dict[str, Any]],
        status: str,
        step_logs: list[dict[str, Any]],
        run_config: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        now = _utcnow()
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO generation_runs (
                    template_id, mode, input_params_json, template_snapshot_json,
                    profile_snapshot_json, config_json, status, rendered_markdown, output_relpath,
                    error_summary, step_logs_json, started_at, finished_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    template_id,
                    mode,
                    _dump_json(input_params),
                    _dump_json(template_snapshot),
                    _dump_json(profile_snapshot),
                    _dump_json(run_config or {}),
                    status,
                    None,
                    None,
                    None,
                    _dump_json(step_logs),
                    now,
                    None,
                ),
            )
            run_id = int(cursor.lastrowid)
        return self.get_run(run_id)

    def update_run(
        self,
        run_id: int,
        *,
        status: str,
        rendered_markdown: str | None,
        output_relpath: str | None,
        error_summary: str | None,
        step_logs: list[dict[str, Any]],
    ) -> dict[str, Any]:
        self.get_run(run_id)
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE generation_runs
                SET status = ?, rendered_markdown = ?, output_relpath = ?,
                    error_summary = ?, step_logs_json = ?, finished_at = ?
                WHERE id = ?
                """,
                (
                    status,
                    rendered_markdown,
                    output_relpath,
                    error_summary,
                    _dump_json(step_logs),
                    _utcnow(),
                    run_id,
                ),
            )
        return self.get_run(run_id)

    def list_runs(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM generation_runs ORDER BY started_at DESC, id DESC"
            ).fetchall()
        return [self._row_to_run(row) for row in rows]

    def get_run(self, run_id: int) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM generation_runs WHERE id = ?",
                (run_id,),
            ).fetchone()
        if row is None:
            raise ReportGenerationError(f"Run {run_id} not found.")
        return self._row_to_run(row)

    def delete_run(self, run_id: int) -> None:
        with self._connect() as conn:
            cursor = conn.execute(
                "DELETE FROM generation_runs WHERE id = ?",
                (run_id,),
            )
            if cursor.rowcount == 0:
                raise ReportGenerationError(f"Run {run_id} not found.")

    # ------------------------------------------------------------------
    # Settings
    # ------------------------------------------------------------------
    def get_settings(self) -> dict[str, Any]:
        with self._connect() as conn:
            rows = conn.execute("SELECT key, value_json FROM settings").fetchall()
        result = {}
        for row in rows:
            result[row["key"]] = json.loads(row["value_json"])
        return {
            "llm": result.get("llm", {}),
            "ragflow": result.get("ragflow", {}),
            "output": result.get("output", {}),
            "mock_mode": result.get("mock_mode", False),
        }

    def update_settings(self, settings: dict[str, Any]) -> dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        with self._connect() as conn:
            for key, value in settings.items():
                conn.execute(
                    "INSERT OR REPLACE INTO settings (key, value_json, updated_at) VALUES (?, ?, ?)",
                    (key, json.dumps(value, ensure_ascii=False), now),
                )
        return self.get_settings()

    @staticmethod
    def _row_to_template(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "name": row["name"],
            "markdown_source": row["markdown_source"],
            "fillings": _load_json(row["fillings_json"], {}),
            "example_params": _load_json(row["example_params_json"], {}),
            "note": row["note"],
            "revision": row["revision"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    @staticmethod
    def _row_to_profile(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "name": row["name"],
            "type": row["type"],
            "config": _load_json(row["config_json"], {}),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    @staticmethod
    def _row_to_run(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "template_id": row["template_id"],
            "mode": row["mode"],
            "input_params": _load_json(row["input_params_json"], {}),
            "template_snapshot": _load_json(row["template_snapshot_json"], {}),
            "profile_snapshot": _load_json(row["profile_snapshot_json"], []),
            "config": _load_json(row["config_json"], {}),
            "status": row["status"],
            "rendered_markdown": row["rendered_markdown"],
            "output_relpath": row["output_relpath"],
            "error_summary": row["error_summary"],
            "step_logs": _load_json(row["step_logs_json"], []),
            "started_at": row["started_at"],
            "finished_at": row["finished_at"],
        }

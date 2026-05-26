"""Template persistence for Markdown source and legacy fillings."""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import yaml

from report_agent.core.template_compiler import TemplateCompiler
from report_agent.exceptions import ReportGenerationError


DEFAULT_STORE_DIR = Path("templates")


def _sanitize_filename(name: str) -> str:
    """Convert a title to a safe filename."""
    safe = re.sub(r"[^\w\s-]", "", name).strip().replace(" ", "_")
    return safe or "template"


def _extract_title(markdown_text: str) -> str:
    """Extract the first H1 heading as title, fallback to first line."""
    for line in markdown_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped.lstrip("# ").strip()
    for line in markdown_text.splitlines():
        if line.strip():
            return line.strip()[:50]
    return "untitled"


class TemplateStore:
    """Save and load template records."""

    def __init__(self, store_dir: str | Path = DEFAULT_STORE_DIR) -> None:
        self.store_dir = Path(store_dir)
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.compiler = TemplateCompiler()

    def save(
        self,
        template: str,
        fillings: dict[str, dict[str, Any]],
        name: Optional[str] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> Path:
        """Save a template with its explicit legacy fillings config."""
        title = name or _extract_title(template)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{_sanitize_filename(title)}_{timestamp}.yaml"
        filepath = self.store_dir / filename

        compiled = self.compiler.compile_or_raise(
            template,
            explicit_fillings=fillings,
        )
        explicit_fillings = {
            key: value
            for key, value in fillings.items()
            if key not in compiled.compiled_fillings
        }

        record: dict[str, Any] = {
            "template": template,
            "fillings": explicit_fillings,
            "saved_at": datetime.now().isoformat(),
        }
        if metadata:
            record["metadata"] = metadata

        with open(filepath, "w", encoding="utf-8") as f:
            yaml.dump(
                record,
                f,
                sort_keys=False,
                allow_unicode=True,
                default_flow_style=False,
            )

        return filepath

    def load(self, filename: str) -> dict[str, Any]:
        """Load a saved template record by filename."""
        record = self._load_record(filename)
        template = record.get("template", "")
        stored_fillings = record.get("fillings", {}) or {}
        compiled = self.compiler.compile_or_raise(
            template,
            explicit_fillings=stored_fillings,
        )

        effective_fillings = {
            key: dict(value)
            for key, value in stored_fillings.items()
            if key not in compiled.compiled_fillings
        }
        effective_fillings.update(compiled.compiled_fillings)

        return {
            **record,
            "template": template,
            "fillings": effective_fillings,
        }

    def list_templates(self) -> list[dict[str, Any]]:
        """List all saved templates with their metadata."""
        results: list[dict[str, Any]] = []
        for filepath in sorted(
            self.store_dir.glob("*.yaml"),
            key=lambda path: path.stat().st_mtime,
            reverse=True,
        ):
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    record = yaml.safe_load(f) or {}
                template = record.get("template", "")
                stored_fillings = record.get("fillings", {}) or {}
                compiled = self.compiler.compile(
                    template,
                    explicit_fillings=stored_fillings,
                )
                placeholder_count = len(
                    set(stored_fillings) | set(compiled.compiled_fillings)
                )
                results.append(
                    {
                        "filename": filepath.name,
                        "title": _extract_title(template),
                        "saved_at": record.get("saved_at", ""),
                        "placeholder_count": placeholder_count,
                    }
                )
            except Exception:
                continue
        return results

    def delete(self, filename: str) -> None:
        """Delete a saved template."""
        filepath = self.store_dir / filename
        if filepath.exists():
            filepath.unlink()

    def _load_record(self, filename: str) -> dict[str, Any]:
        filepath = self.store_dir / filename
        if not filepath.exists():
            raise ReportGenerationError(f"模板文件不存在: {filepath}")

        with open(filepath, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

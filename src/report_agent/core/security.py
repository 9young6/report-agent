"""Shared security utilities for validation and sanitization."""
from __future__ import annotations

from pathlib import Path

from report_agent.exceptions import ReportGenerationError


def validate_select_query(query: str) -> None:
    """Validate that *query* is a single SELECT statement."""
    stripped = query.strip()
    if ";" in stripped:
        raise ReportGenerationError(
            f"查询不允许包含分号: {query[:50]}..."
        )
    parts = stripped.split(None, 1)
    if not parts or parts[0].upper() != "SELECT":
        raise ReportGenerationError(
            f"查询只允许 SELECT 语句: {query[:50]}..."
        )


def _validate_path(
    path_str: str | Path,
    base_dir: str | Path | None = None,
    label: str = "Path",
) -> Path:
    """Validate that *path_str* does not traverse outside *base_dir*."""
    path = Path(path_str)
    if ".." in path.parts:
        raise ReportGenerationError(
            f"{label} contains a disallowed '..' component: {path_str}"
        )

    resolved = path.resolve()

    if base_dir is not None:
        base = Path(base_dir).resolve()
        try:
            resolved.relative_to(base)
        except ValueError:
            raise ReportGenerationError(
                f"{label} must stay within {base}: {path_str}"
            ) from None

    return resolved


def validate_output_path(
    output_path: str | Path,
    base_dir: str | Path | None = None,
) -> Path:
    """Validate that *output_path* does not traverse outside *base_dir*."""
    return _validate_path(output_path, base_dir, "Output path")


def validate_file_path(
    file_path: str | Path,
    base_dir: str | Path | None = None,
) -> Path:
    """Validate that *file_path* does not traverse outside *base_dir*."""
    return _validate_path(file_path, base_dir, "File path")


def validate_relative_workspace_path(
    path_str: str | Path,
    base_dir: str | Path,
    label: str = "Path",
) -> Path:
    """Validate a relative path within a controlled workspace directory."""
    raw = str(path_str)
    path = Path(path_str)
    if "://" in raw:
        raise ReportGenerationError(
            f"{label} cannot use a URI or scheme-based value: {raw}"
        )
    if path.is_absolute():
        raise ReportGenerationError(
            f"{label} must be relative to the controlled workspace: {raw}"
        )
    return _validate_path(Path(base_dir) / path, base_dir=base_dir, label=label)

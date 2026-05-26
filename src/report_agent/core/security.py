"""Shared security utilities for validation and sanitization."""
from __future__ import annotations

from pathlib import Path

from report_agent.exceptions import ReportGenerationError


def validate_select_query(query: str) -> None:
    """Validate that *query* is a single SELECT statement.

    Raises:
        ReportGenerationError: If the query contains disallowed patterns.
    """
    stripped = query.strip()
    if ";" in stripped:
        raise ReportGenerationError(
            f"查询不允许包含分号: {query[:50]}..."
        )
    parts = stripped.split(None, 1)
    if not parts or parts[0].upper() != "SELECT":
        raise ReportGenerationError(
            f"查询只允许 SELECT 语句，当前: {query[:50]}..."
        )


def _validate_path(
    path_str: str | Path,
    base_dir: str | Path | None = None,
    label: str = "路径",
) -> Path:
    """Validate that *path_str* does not traverse outside *base_dir*.

    Args:
        path_str: The path to validate.
        base_dir: Optional base directory that the path must remain within.
        label: Human-readable label for error messages (e.g. "输出路径").

    Returns:
        Resolved Path object.

    Raises:
        ReportGenerationError: If path traversal is detected.
    """
    path = Path(path_str)
    if ".." in path.parts:
        raise ReportGenerationError(
            f"{label}包含非法的 '..' 组件: {path_str}"
        )

    resolved = path.resolve()

    if base_dir is not None:
        base = Path(base_dir).resolve()
        try:
            resolved.relative_to(base)
        except ValueError:
            raise ReportGenerationError(
                f"{label}必须位于 {base} 之下，当前: {path_str}"
            ) from None

    return resolved


def validate_output_path(
    output_path: str | Path, base_dir: str | Path | None = None
) -> Path:
    """Validate that *output_path* does not traverse outside *base_dir*."""
    return _validate_path(output_path, base_dir, "输出路径")


def validate_file_path(
    file_path: str | Path, base_dir: str | Path | None = None
) -> Path:
    """Validate that *file_path* does not traverse outside *base_dir*."""
    return _validate_path(file_path, base_dir, "文件路径")

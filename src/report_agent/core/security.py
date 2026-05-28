"""Shared security utilities for validation and sanitization."""
from __future__ import annotations

import re
from pathlib import Path

from report_agent.exceptions import ReportGenerationError

# Keywords that must never appear in a read-only SQL query
_DANGEROUS_KEYWORDS: frozenset[str] = frozenset({
    "INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE",
    "TRUNCATE", "GRANT", "REVOKE", "EXEC", "EXECUTE",
    "REPLACE", "MERGE", "COPY", "LOCK", "UNLOCK",
    "LOAD_FILE", "OUTFILE", "DUMPFILE",
    "INTO", "SET", "CALL", "SHOW",
})


def validate_select_query(query: str) -> None:
    """Validate that *query* is a single SELECT statement.

    Defense-in-depth: also strip SQL comments before checking,
    and reject known DML/DDL keywords.
    """
    stripped = query.strip()

    # Strip line comments (-- ...) and block comments (/* ... */)
    sanitized = re.sub(r"--[^\n]*", "", stripped)
    sanitized = re.sub(r"/\*.*?\*/", "", sanitized, flags=re.DOTALL)
    sanitized = sanitized.strip()

    if not sanitized:
        raise ReportGenerationError("查询不能为空。")

    # Reject semicolons (prevents multi-statement injection)
    if ";" in sanitized:
        raise ReportGenerationError(
            f"查询不允许包含分号: {query[:50]}..."
        )

    # Must start with SELECT (case-insensitive)
    first_word = sanitized.split(None, 1)[0].upper()
    if first_word != "SELECT":
        raise ReportGenerationError(
            f"查询只允许 SELECT 语句: {query[:50]}..."
        )

    # Reject comment-split keywords in the first token (e.g. SEL/**/ECT)
    raw_first = stripped.split(None, 1)[0].upper()
    allowed_raw_first_words = {"SELECT", "WITH", "EXPLAIN"}
    if raw_first not in allowed_raw_first_words:
        raise ReportGenerationError(
            f"查询中首个关键字包含注释混淆: {query[:50]}..."
        )

    # Reject known dangerous keywords as whole words anywhere in the query
    # Check both raw and sanitized text (defense-in-depth against comment-hiding)
    found = set()
    for keyword in _DANGEROUS_KEYWORDS:
        if re.search(rf"\b{keyword}\b", stripped, re.IGNORECASE):
            found.add(keyword)
        elif re.search(rf"\b{keyword}\b", sanitized, re.IGNORECASE):
            found.add(keyword)
    if found:
        raise ReportGenerationError(
            f"查询包含不允许的关键词: {', '.join(sorted(found))}"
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
    """Validate that *output_path* does not traverse outside *base_dir*.

    If *base_dir* is None, defaults to the current working directory.
    """
    if base_dir is None:
        base_dir = Path.cwd()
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

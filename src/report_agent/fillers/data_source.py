"""Resolve data sources for fillers: upstream refs, files, or SQL queries."""
from __future__ import annotations

import re
from typing import Any

import pandas as pd

from report_agent.core.security import validate_select_query
from report_agent.exceptions import ReportGenerationError


_SOURCE_REF_RE = re.compile(r"\{%\s*(\w+)\s*%\}")

_ALLOWED_SCHEMES = {"sqlite", "postgresql", "mysql", "mssql", "oracle"}
_DANGEROUS_PARAMS = {"allow_local_infile", "local_infile", "load_file", "infile"}


def _validate_connection_string(connection_string: str) -> None:
    """Validate that a connection string uses an allowed scheme and no dangerous params."""
    from urllib.parse import urlparse, parse_qs

    parsed = urlparse(connection_string)
    scheme = parsed.scheme.split("+")[0]  # Handle sqlalchemy+psycopg2:// etc.

    if scheme not in _ALLOWED_SCHEMES:
        raise ReportGenerationError(
            f"不支持的数据库协议: '{scheme}'。"
            f"允许的协议: {', '.join(sorted(_ALLOWED_SCHEMES))}"
        )

    params = parse_qs(parsed.query)
    for param in params:
        if param.lower() in _DANGEROUS_PARAMS:
            raise ReportGenerationError(
                f"连接字符串包含不允许的参数: '{param}'"
            )


def resolve_data_source(
    *,
    config: dict[str, Any],
    results: dict[str, Any],
    placeholder_name: str,
    required_mime_types: list[str] | None = None,
) -> pd.DataFrame | None:
    """Resolve a data source from config or upstream results.

    Priority:
    1. config["source"] is a {% ref %} → look up upstream result
    2. config["source"] is a file path → load from disk
    3. config["source_type"] == "sql" → query database
    4. placeholder_name in results → use own upstream result (Pipeline legacy)
    """
    source = config.get("source", "")
    source_type = config.get("source_type", "")
    sql_query = config.get("sql_query", "")
    connection_string = config.get("connection_string", "")

    # 1. Upstream reference: source: "{% other_placeholder %}"
    if source:
        match = _SOURCE_REF_RE.fullmatch(source.strip())
        if match:
            ref_name = match.group(1)
            if ref_name not in results:
                raise ReportGenerationError(
                    f"上游占位符 '{ref_name}' 未找到（'{placeholder_name}' 引用它）"
                )
            upstream = results[ref_name]
            return _extract_dataframe(upstream, ref_name, placeholder_name, required_mime_types)

    # 2. File path
    if source:
        return _load_file(source, source_type)

    # 3. SQL query
    if source_type == "sql" or sql_query:
        return _load_sql(connection_string, sql_query, placeholder_name)

    # 4. Legacy: own upstream result (used by PipelineFiller)
    if placeholder_name in results:
        upstream = results[placeholder_name]
        return _extract_dataframe(upstream, placeholder_name, placeholder_name, required_mime_types)

    return None


def _extract_dataframe(
    upstream: Any,
    ref_name: str,
    placeholder_name: str,
    required_mime_types: list[str] | None,
) -> pd.DataFrame:
    from report_agent.fillers.result import FillerResult

    if isinstance(upstream, FillerResult):
        if required_mime_types and upstream.mime_type not in required_mime_types:
            raise ReportGenerationError(
                f"上游 '{ref_name}' 的数据类型是 {upstream.mime_type}，"
                f"但 '{placeholder_name}' 需要 {required_mime_types}"
            )
        if upstream.is_dataframe:
            return upstream.value
        if upstream.mime_type == "application/json":
            return pd.DataFrame(upstream.value)
        # Try to parse text as markdown table or csv
        text = upstream.as_text()
        return _dataframe_from_text(text)

    if isinstance(upstream, pd.DataFrame):
        return upstream

    if isinstance(upstream, str):
        return _dataframe_from_text(upstream)

    raise ReportGenerationError(
        f"无法将上游 '{ref_name}' 的数据转换为 DataFrame（'{placeholder_name}'）"
    )


def _dataframe_from_text(text: str) -> pd.DataFrame:
    """Best-effort conversion of text to DataFrame."""
    # Try markdown table
    lines = text.strip().splitlines()
    if len(lines) >= 2 and "|" in lines[0]:
        # Remove separator line, strip pipes
        data_lines = [line for line in lines if "---" not in line and line.strip()]
        cleaned = [line.strip("|").split("|") for line in data_lines]
        if cleaned:
            header = [c.strip() for c in cleaned[0]]
            rows = [[c.strip() for c in row] for row in cleaned[1:]]
            return pd.DataFrame(rows, columns=header)
    # Try CSV
    try:
        from io import StringIO
        return pd.read_csv(StringIO(text))
    except Exception:
        pass
    raise ReportGenerationError("无法将文本转换为 DataFrame")


def _load_file(source: str, source_type: str) -> pd.DataFrame:
    from report_agent.core.security import validate_file_path

    path = validate_file_path(source)
    ext = path.suffix.lower()
    if source_type == "csv" or ext == ".csv":
        return pd.read_csv(path)
    if source_type in ("excel", "xlsx") or ext in (".xlsx", ".xls"):
        return pd.read_excel(path)
    # Default to CSV
    return pd.read_csv(path)


def _load_sql(connection_string: str, sql_query: str, placeholder_name: str) -> pd.DataFrame:
    from sqlalchemy import create_engine, text

    if not connection_string:
        raise ReportGenerationError(
            f"'{placeholder_name}' 的 sql 数据源缺少 connection_string"
        )
    if not sql_query:
        raise ReportGenerationError(
            f"'{placeholder_name}' 的 sql 数据源缺少 sql_query"
        )
    validate_select_query(sql_query)
    _validate_connection_string(connection_string)
    engine = create_engine(connection_string)
    try:
        with engine.connect() as conn:
            return pd.read_sql(text(sql_query), conn)
    finally:
        engine.dispose()

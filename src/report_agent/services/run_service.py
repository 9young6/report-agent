"""Run orchestration: resolve profiles, render inputs, build output paths."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from jinja2 import StrictUndefined
from jinja2.sandbox import SandboxedEnvironment
from jinja2.exceptions import UndefinedError

from report_agent.core.security import validate_relative_workspace_path
from report_agent.core.utils import _utcnow, sanitize_filename
from report_agent.core.workbench_store import WorkbenchStore
from report_agent.exceptions import ReportGenerationError


from .config_service import get_generator, collect_generator_config
from .validation import (
    merge_compiled_fillings,
    validate_runtime_fillings,
    validate_run_fillings_ready,
    validate_template_payload,
)

LOGGER = logging.getLogger("report_agent")

# Jinja2 environments for parameter rendering
_template_render_env = SandboxedEnvironment(
    undefined=StrictUndefined,
    block_start_string="[%", block_end_string="%]",
)
_value_render_env = SandboxedEnvironment(undefined=StrictUndefined)


def append_step(step_logs: list[dict[str, Any]], step: str, message: str) -> None:
    step_logs.append({"step": step, "message": message, "at": _utcnow()})


def resolve_profiles(
    profile_ids: list[int],
    workbench: WorkbenchStore,
) -> list[dict[str, Any]]:
    profiles: list[dict[str, Any]] = []
    for profile_id in profile_ids:
        try:
            profiles.append(workbench.get_profile(profile_id))
        except ReportGenerationError as exc:
            raise ReportGenerationError(f"Profile {profile_id} not found.") from exc
    return profiles


def render_value(value: Any, params: dict[str, Any]) -> Any:
    if isinstance(value, str):
        return _value_render_env.from_string(value).render(params)
    if isinstance(value, dict):
        return {key: render_value(inner, params) for key, inner in value.items()}
    if isinstance(value, list):
        return [render_value(inner, params) for inner in value]
    return value


def render_single_run_inputs(
    markdown_source: str,
    fillings: dict[str, dict[str, Any]],
    params: dict[str, Any],
) -> tuple[str, dict[str, dict[str, Any]]]:
    try:
        rendered_template = _template_render_env.from_string(markdown_source).render(params)
        rendered_fillings = {
            name: {
                key: render_value(value, params)
                for key, value in config.items()
            }
            for name, config in fillings.items()
        }
        return rendered_template, rendered_fillings
    except UndefinedError as exc:
        raise ReportGenerationError(f"Missing input parameter for run rendering: {exc}") from exc


def build_output_path(
    *,
    mode: str,
    output_dir: str | None,
    template_name: str,
    run_id: int,
    workbench: WorkbenchStore,
) -> tuple[Path, str | None]:
    filename = f"{sanitize_filename(template_name) or 'report'}_{run_id}.docx"
    if mode == "dry_run":
        scratch = workbench.workspace_dir / "reports" / "_dry_run"
        scratch.mkdir(parents=True, exist_ok=True)
        return scratch / filename, None

    if not output_dir:
        raise ReportGenerationError(
            "Generate mode requires an output profile with a relative output_dir."
        )

    resolved_dir = validate_relative_workspace_path(
        output_dir,
        workbench.workspace_dir,
        label="Output directory",
    )
    resolved_dir.mkdir(parents=True, exist_ok=True)
    relpath = (Path(output_dir) / filename).as_posix()
    return resolved_dir / filename, relpath


async def execute_run(
    *,
    workbench: WorkbenchStore,
    template_record: dict[str, Any],
    profile_ids: list[int],
    input_params: dict[str, Any],
    mode: str,
    fallback_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Execute a full run and return the result dict (for JSONResponse)."""
    # Merge workbench settings as base, then overlay fallback_config
    wb_settings = workbench.get_settings()
    merged_config: dict[str, Any] = {}
    if wb_settings.get("mock_mode"):
        merged_config["mock_mode"] = True
    for section in ("llm", "ragflow", "output"):
        for key, val in (wb_settings.get(section) or {}).items():
            # Map settings keys to generator kwargs
            if section == "llm" and key == "endpoint":
                merged_config["llm_endpoint"] = val
            elif section == "llm" and key == "api_key":
                merged_config["llm_api_key"] = val
            elif section == "llm" and key == "model":
                merged_config["llm_model"] = val
            elif section == "ragflow" and key == "endpoint":
                merged_config["ragflow_endpoint"] = val
            elif section == "ragflow" and key == "api_key":
                merged_config["ragflow_api_key"] = val
            elif section == "output" and key == "output_dir":
                output_dir = val
            elif section == "output" and key == "font_name":
                merged_config["font_name"] = val
    # Fallback config from request takes precedence
    if fallback_config:
        merged_config.update(fallback_config)

    profiles = resolve_profiles(profile_ids, workbench=workbench)
    generator_config, output_dir = collect_generator_config(
        profiles,
        fallback_config=merged_config or None,
    )

    effective_fillings = merge_compiled_fillings(
        template_record["markdown_source"],
        template_record["fillings"],
    )
    validate_runtime_fillings(workbench.workspace_dir, effective_fillings)
    validate_run_fillings_ready(
        template_record["markdown_source"],
        effective_fillings,
    )

    rendered_template, rendered_fillings = render_single_run_inputs(
        template_record["markdown_source"],
        effective_fillings,
        input_params,
    )

    step_logs: list[dict[str, Any]] = []
    append_step(step_logs, "validated", "Request validated.")
    append_step(step_logs, "template", f"Resolved template '{template_record['name']}'.")
    append_step(step_logs, "profiles", f"Resolved {len(profiles)} profile(s).")

    run = workbench.create_run(
        template_id=template_record.get("id"),
        mode=mode,
        input_params=input_params,
        template_snapshot=template_record,
        profile_snapshot=profiles,
        status="running",
        step_logs=step_logs,
        run_config=fallback_config or {},
    )

    output_path, output_relpath = build_output_path(
        mode=mode,
        output_dir=output_dir,
        template_name=template_record["name"],
        run_id=run["id"],
        workbench=workbench,
    )
    append_step(step_logs, "render", "Prepared generator inputs.")

    generator = get_generator(generator_config)
    generator.dry_run = mode == "dry_run"

    try:
        rendered_markdown = await generator.generate(
            template=rendered_template,
            output=output_path,
            fillings=rendered_fillings,
        )
    except ReportGenerationError as exc:
        append_step(step_logs, "failed", str(exc))
        return workbench.update_run(
            run["id"],
            status="failed",
            rendered_markdown=None,
            output_relpath=None,
            error_summary=str(exc),
            step_logs=step_logs,
        )
    except Exception as exc:
        LOGGER.exception("Unexpected error in /runs")
        append_step(step_logs, "failed", "Internal server error")
        return workbench.update_run(
            run["id"],
            status="failed",
            rendered_markdown=None,
            output_relpath=None,
            error_summary="Internal server error",
            step_logs=step_logs,
        )

    append_step(step_logs, "completed", "Run completed successfully.")
    return workbench.update_run(
        run["id"],
        status="succeeded",
        rendered_markdown=rendered_markdown,
        output_relpath=output_relpath,
        error_summary=None,
        step_logs=step_logs,
    )


async def retry_run(
    workbench: WorkbenchStore,
    run_id: int,
) -> dict[str, Any]:
    """Re-execute a run using its stored snapshots."""
    original = workbench.get_run(run_id)
    if original.get("status") == "running":
        raise ReportGenerationError("Cannot retry a running job.")

    template_snapshot = original.get("template_snapshot") or {}
    input_params = original.get("input_params") or {}
    run_config = original.get("config") or {}

    template_record = {
        "id": original.get("template_id"),
        "name": template_snapshot.get("name", "retry"),
        "markdown_source": template_snapshot.get("markdown_source", ""),
        "fillings": template_snapshot.get("fillings", {}),
        "example_params": template_snapshot.get("example_params", {}),
    }

    return await execute_run(
        workbench=workbench,
        template_record=template_record,
        profile_ids=[],
        input_params=input_params,
        mode=original.get("mode", "generate"),
        fallback_config=run_config,
    )

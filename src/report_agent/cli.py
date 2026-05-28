"""Command-line interface."""
from __future__ import annotations

import asyncio
from pathlib import Path

import click

from report_agent.batch import BatchGenerator
from report_agent.core.security import validate_output_path
from report_agent.exceptions import ReportGenerationError
from report_agent.dev_runner import run_dev_servers
from report_agent.generator import ReportGenerator


@click.group()
def main() -> None:
    """Report Agent: Generate reports from templates using AI workflows."""
    pass


@main.command()
@click.option(
    "--config", "-c", required=True, type=click.Path(exists=True, path_type=Path),
    help="YAML config file with fillings and endpoints",
)
@click.option(
    "--template", "-t", required=True, type=click.Path(exists=True, path_type=Path),
    help="Markdown template file",
)
@click.option(
    "--output", "-o", required=True, type=click.Path(path_type=Path),
    help="Output DOCX path",
)
def generate(config: Path, template: Path, output: Path) -> None:
    """Generate a report from template and YAML config."""
    asyncio.run(_async_generate(config, template, output))


async def _async_generate(config: Path, template: Path, output: Path) -> None:
    validate_output_path(output)
    try:
        gen = ReportGenerator.from_config(config)
        await gen.generate(
            template=template,
            output=output,
            config_path=config,
        )
        if not gen.dry_run:
            click.echo(f"Report saved to {output}")
    except ReportGenerationError as exc:
        click.echo(f"[错误] {exc}", err=True)
        raise click.ClickException(str(exc)) from exc


@main.command()
@click.option(
    "--config", "-c", required=True, type=click.Path(exists=True, path_type=Path),
    help="YAML config file with fillings, batch params and output_pattern",
)
@click.option(
    "--template", "-t", required=True, type=click.Path(exists=True, path_type=Path),
    help="Markdown template file",
)
@click.option(
    "--output-dir", "-d", type=click.Path(path_type=Path),
    help="Base output directory (optional)",
)
def batch(config: Path, template: Path, output_dir: Path | None) -> None:
    """Generate multiple reports from a parameter matrix."""
    asyncio.run(_async_batch(config, template, output_dir))


async def _async_batch(config: Path, template: Path, output_dir: Path | None) -> None:
    try:
        batch_gen = BatchGenerator.from_config(config)
        outputs = await batch_gen.run_from_config(
            template=template,
            output_dir=output_dir,
        )
        click.echo(f"Generated {len(outputs)} reports:")
        for p in outputs:
            click.echo(f"  - {p}")
    except ReportGenerationError as exc:
        click.echo(f"[错误] {exc}", err=True)
        raise click.ClickException(str(exc)) from exc


@main.command()
@click.option("--host", default="0.0.0.0", help="Bind host")
@click.option("--port", default=8000, type=int, help="Bind port")
@click.option("--reload", is_flag=True, help="Enable auto-reload (dev)")
def serve(host: str, port: int, reload: bool) -> None:
    """Start the FastAPI report generation service."""
    import uvicorn

    uvicorn.run(
        "report_agent.api.server:app",
        host=host,
        port=port,
        reload=reload,
    )


@main.command()
@click.option("--api-host", default="127.0.0.1", help="Backend bind host")
@click.option("--api-port", default=8000, type=int, help="Backend bind port")
@click.option("--frontend-host", default="127.0.0.1", help="Frontend bind host")
@click.option("--frontend-port", default=5173, type=int, help="Frontend bind port")
def dev(api_host: str, api_port: int, frontend_host: str, frontend_port: int) -> None:
    """Start backend and frontend together for local development."""
    run_dev_servers(
        api_host=api_host,
        api_port=api_port,
        frontend_host=frontend_host,
        frontend_port=frontend_port,
        repo_root=Path(__file__).resolve().parents[2],
    )


if __name__ == "__main__":
    main()

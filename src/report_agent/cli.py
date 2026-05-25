"""Command-line interface."""
from __future__ import annotations

import asyncio
from pathlib import Path

import click

from report_agent.generator import ReportGenerationError, ReportGenerator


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


if __name__ == "__main__":
    main()

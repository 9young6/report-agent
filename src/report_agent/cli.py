"""Command-line interface."""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Optional

import click
import yaml
from rich import print as rprint

# Trigger node registration on import
import report_agent.nodes  # noqa: F401

from report_agent.core.config import WorkflowConfig
from report_agent.core.exporter import MarkdownExporter
from report_agent.core.parser import TemplateParser
from report_agent.core.scheduler import DAGScheduler


@click.group()
def main() -> None:
    """Report Agent: Generate reports from templates using AI workflows."""
    pass


@main.command()
@click.option("--config", "-c", required=True, type=click.Path(exists=True, path_type=Path), help="Workflow YAML config")
@click.option("--template", "-t", required=True, type=click.Path(exists=True, path_type=Path), help="Markdown template file")
@click.option("--output", "-o", required=True, type=click.Path(path_type=Path), help="Output DOCX path")
@click.option("--verbose", "-v", is_flag=True, help="Verbose output")
def generate(config: Path, template: Path, output: Path, verbose: bool) -> None:
    """Generate a report from template and workflow config."""
    asyncio.run(_async_generate(config, template, output, verbose))


async def _async_generate(config: Path, template: Path, output: Path, verbose: bool) -> None:
    """Async implementation of report generation."""
    with open(config, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    workflow = WorkflowConfig.model_validate(raw)

    if verbose:
        rprint(f"[blue]Loaded workflow with {len(workflow.nodes)} nodes[/blue]")

    template_text = template.read_text(encoding="utf-8")
    parser = TemplateParser(template_text)
    placeholders = parser.parse()

    if verbose:
        rprint(f"[blue]Found {len(placeholders)} placeholders[/blue]")

    scheduler = DAGScheduler(workflow)
    results = await scheduler.run()

    if verbose:
        for node_id in results:
            text = str(results[node_id].get("result", ""))[:80]
            rprint(f"[green]{node_id}[/green]: {text}...")

    rendered = parser.render(results)

    exporter = MarkdownExporter()
    exporter.export(rendered, str(output), title=output.stem)
    rprint(f"[bold green]Report saved to {output}[/bold green]")

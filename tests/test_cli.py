"""Tests for CLI."""
from __future__ import annotations

from click.testing import CliRunner
from report_agent.cli import main


def test_cli_help():
    runner = CliRunner()
    result = runner.invoke(main, ["--help"])
    assert result.exit_code == 0
    assert "generate" in result.output


def test_generate_missing_args():
    runner = CliRunner()
    result = runner.invoke(main, ["generate"])
    assert result.exit_code != 0
    assert "Missing option" in result.output

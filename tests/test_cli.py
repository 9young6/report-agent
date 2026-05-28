"""Tests for CLI."""
from __future__ import annotations

import yaml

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


def test_cli_batch_help():
    runner = CliRunner()
    result = runner.invoke(main, ["batch", "--help"])
    assert result.exit_code == 0
    assert "--config" in result.output
    assert "--template" in result.output


def test_cli_serve_help():
    runner = CliRunner()
    result = runner.invoke(main, ["serve", "--help"])
    assert result.exit_code == 0
    assert "--host" in result.output
    assert "--port" in result.output


def test_cli_batch_generate(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    template = tmp_path / "tmpl.md"
    template.write_text("Report for {% item %}", encoding="utf-8")

    config = tmp_path / "cfg.yaml"
    cfg = {
        "mock_mode": True,
        "fillings": {
            "item": {"type": "llm", "prompt": "Item: {{item}}"},
        },
        "batch": {
            "params": {"item": ["Q1"]},
            "output_pattern": "report_{{item}}.docx",
        },
    }
    config.write_text(yaml.safe_dump(cfg), encoding="utf-8")

    runner = CliRunner()
    result = runner.invoke(main, [
        "batch",
        "--config", str(config),
        "--template", str(template),
        "--output-dir", str(tmp_path),
    ])
    assert result.exit_code == 0
    assert "Generated 1 reports" in result.output
    assert (tmp_path / "report_Q1.docx").exists()

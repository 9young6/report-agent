"""Tests for startup wrappers and documentation."""
from __future__ import annotations

from pathlib import Path


def test_start_scripts_delegate_to_cli():
    assert "report-agent serve" in Path("start_server.sh").read_text(encoding="utf-8")
    assert "report-agent serve" in Path("start_server.ps1").read_text(encoding="utf-8")
    assert "report-agent dev" in Path("start_dev.sh").read_text(encoding="utf-8")
    assert "report-agent dev" in Path("start_dev.ps1").read_text(encoding="utf-8")


def test_readmes_document_single_app_startup():
    root_readme = Path("README.md").read_text(encoding="utf-8")
    frontend_readme = Path("frontend/README.md").read_text(encoding="utf-8")

    assert "report-agent dev" in root_readme
    assert "report-agent serve" in root_readme
    assert "frontend/dist" in root_readme
    assert "report-agent dev" in frontend_readme

"""Tests for Markdown to DOCX exporter."""
from __future__ import annotations

from docx import Document
from report_agent.core.exporter import MarkdownExporter


def test_export_heading_and_paragraph(tmp_path):
    md = "# Title\n\nThis is a paragraph.\n\n## Section\n\nAnother paragraph."
    exporter = MarkdownExporter()
    output = tmp_path / "out.docx"
    exporter.export(md, str(output))

    doc = Document(str(output))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    assert "Title" in paragraphs[0]
    assert "This is a paragraph." in paragraphs
    assert "Section" in paragraphs


def test_export_table(tmp_path):
    md = "| A | B |\n|---|---|\n| 1 | 2 |"
    exporter = MarkdownExporter()
    output = tmp_path / "out.docx"
    exporter.export(md, str(output))

    doc = Document(str(output))
    assert len(doc.tables) == 1
    assert doc.tables[0].cell(0, 0).text == "A"
    assert doc.tables[0].cell(1, 1).text == "2"


def test_export_list(tmp_path):
    md = "- Bullet item\n\n1. Numbered item"
    exporter = MarkdownExporter()
    output = tmp_path / "out.docx"
    exporter.export(md, str(output))

    doc = Document(str(output))
    styles = [p.style.name for p in doc.paragraphs if p.text.strip()]
    assert any("List Bullet" in s for s in styles)
    assert any("List Number" in s for s in styles)


def test_export_inline_formatting(tmp_path):
    md = "This is **bold** and *italic* text."
    exporter = MarkdownExporter()
    output = tmp_path / "out.docx"
    exporter.export(md, str(output))

    doc = Document(str(output))
    p = doc.paragraphs[0]
    runs = p.runs
    assert any(run.bold for run in runs)
    assert any(run.italic for run in runs)


def test_export_with_title(tmp_path):
    md = "# Heading"
    exporter = MarkdownExporter()
    output = tmp_path / "out.docx"
    exporter.export(md, str(output), title="My Report")

    doc = Document(str(output))
    assert doc.paragraphs[0].text == "My Report"

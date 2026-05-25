"""Markdown to DOCX exporter with CJK font support."""
from __future__ import annotations

import re
from typing import Optional

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt


def _set_run_font(run, font_name: str = "SimSun") -> None:
    """Set font for a run, including CJK fallback."""
    run.font.name = font_name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), font_name)


class MarkdownExporter:
    """Convert Markdown text to a DOCX document."""

    def __init__(self, font_name: str = "SimSun") -> None:
        self.font_name = font_name

    def export(
        self,
        markdown_text: str,
        output_path: str,
        title: Optional[str] = None,
    ) -> None:
        doc = Document()
        if title:
            heading = doc.add_heading(title, level=0)
            for run in heading.runs:
                _set_run_font(run, self.font_name)

        lines = markdown_text.splitlines()
        i = 0
        while i < len(lines):
            line = lines[i]
            stripped = line.strip()

            if not stripped:
                i += 1
                continue

            # Headings
            if stripped.startswith("#"):
                level = len(stripped) - len(stripped.lstrip("#"))
                text = stripped.lstrip("#").strip()
                p = doc.add_heading(text, level=min(level, 6))
                for run in p.runs:
                    _set_run_font(run, self.font_name)
                i += 1
                continue

            # Tables
            if "|" in stripped and i + 1 < len(lines) and "---" in lines[i + 1]:
                i = self._process_table(doc, lines, i)
                continue

            # Bullet lists
            if stripped.startswith(("- ", "* ")):
                text = stripped[2:]
                p = doc.add_paragraph(text, style="List Bullet")
                for run in p.runs:
                    _set_run_font(run, self.font_name)
                i += 1
                continue

            # Numbered lists
            match = re.match(r"^(\d+)\.\s+(.*)", stripped)
            if match:
                p = doc.add_paragraph(match.group(2), style="List Number")
                for run in p.runs:
                    _set_run_font(run, self.font_name)
                i += 1
                continue

            # Regular paragraph with inline formatting
            p = doc.add_paragraph()
            self._add_formatted_text(p, stripped)
            i += 1

        doc.save(output_path)

    def _process_table(self, doc: Document, lines: list[str], start: int) -> int:
        rows: list[list[str]] = []
        i = start
        while i < len(lines) and "|" in lines[i]:
            cells = [c.strip() for c in lines[i].split("|")]
            if cells and not cells[0]:
                cells = cells[1:]
            if cells and not cells[-1]:
                cells = cells[:-1]
            if cells and not all(set(c) <= {"-", ":", "|"} for c in cells):
                rows.append(cells)
            i += 1

        if rows:
            num_cols = max(len(r) for r in rows)
            table = doc.add_table(rows=len(rows), cols=num_cols)
            table.style = "Table Grid"
            for r_idx, row_cells in enumerate(rows):
                for c_idx in range(num_cols):
                    cell = table.cell(r_idx, c_idx)
                    cell.text = row_cells[c_idx] if c_idx < len(row_cells) else ""
                    for paragraph in cell.paragraphs:
                        for run in paragraph.runs:
                            _set_run_font(run, self.font_name)
        return i

    def _add_formatted_text(self, paragraph, text: str) -> None:
        parts = re.split(r"(\*\*.*?\*\*|\*.*?\*)", text)
        for part in parts:
            run = paragraph.add_run()
            if part.startswith("**") and part.endswith("**"):
                run.text = part[2:-2]
                run.bold = True
            elif part.startswith("*") and part.endswith("*"):
                run.text = part[1:-1]
                run.italic = True
            else:
                run.text = part
            _set_run_font(run, self.font_name)

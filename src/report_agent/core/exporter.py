"""Markdown to DOCX exporter."""
from __future__ import annotations

import re
from typing import Optional

from docx import Document


class MarkdownExporter:
    """Convert Markdown text to a DOCX document."""

    def export(
        self,
        markdown_text: str,
        output_path: str,
        title: Optional[str] = None,
    ) -> None:
        """Render Markdown into a DOCX file."""
        doc = Document()
        if title:
            doc.add_heading(title, level=0)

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
                doc.add_heading(text, level=min(level, 6))
                i += 1
                continue

            # Tables
            if "|" in stripped and i + 1 < len(lines) and "---" in lines[i + 1]:
                i = self._process_table(doc, lines, i)
                continue

            # Bullet lists
            if stripped.startswith(("- ", "* ")):
                text = stripped[2:]
                doc.add_paragraph(text, style="List Bullet")
                i += 1
                continue

            # Numbered lists
            match = re.match(r"^(\d+)\.\s+(.*)", stripped)
            if match:
                doc.add_paragraph(match.group(2), style="List Number")
                i += 1
                continue

            # Regular paragraph with inline formatting
            p = doc.add_paragraph()
            self._add_formatted_text(p, stripped)
            i += 1

        doc.save(output_path)

    def _process_table(self, doc: Document, lines: list[str], start: int) -> int:
        """Parse a Markdown table and add it to the document."""
        rows: list[list[str]] = []
        i = start
        while i < len(lines) and "|" in lines[i]:
            cells = [c.strip() for c in lines[i].split("|")]
            # Remove empty leading/trailing cells from leading/trailing pipes
            if cells and not cells[0]:
                cells = cells[1:]
            if cells and not cells[-1]:
                cells = cells[:-1]
            # Skip separator rows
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
        return i

    def _add_formatted_text(self, paragraph, text: str) -> None:
        """Add text to a paragraph with basic inline formatting."""
        # Split by **bold** and *italic* markers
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

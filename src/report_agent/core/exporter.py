"""Markdown to DOCX exporter with formal Chinese document formatting."""
from __future__ import annotations

import re
from typing import Optional

from docx import Document
from docx.enum.text import WD_LINE_SPACING, WD_PARAGRAPH_ALIGNMENT
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

# Formatting constants
TITLE_FONT_SIZE = Pt(16)      # 三号 / 16磅
BODY_FONT_SIZE = Pt(12)       # 小四 / 12磅
LINE_SPACING = Pt(22)         # 固定值 22磅
HEADING_SPACE_BEFORE = Pt(12) # 段前 0.5 行 ≈ 12pt
HEADING_SPACE_AFTER = Pt(12)  # 段后 0.5 行 ≈ 12pt
PAGE_MARGIN_TOP = Cm(2.54)
PAGE_MARGIN_BOTTOM = Cm(2.54)
PAGE_MARGIN_LEFT = Cm(3.17)
PAGE_MARGIN_RIGHT = Cm(3.17)
HANGING_INDENT = Cm(0.74)     # 悬挂缩进 2 字符 ≈ 0.74cm


def _set_run_font(run, font_name: str = "SimSun", size: Optional[Pt] = None,
                  bold: bool = False, italic: bool = False) -> None:
    """Set font properties for a run."""
    run.font.name = font_name
    run.font.size = size or BODY_FONT_SIZE
    run.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
    if bold:
        run.font.bold = True
    if italic:
        run.font.italic = True
    # CJK fallback via East Asian font
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = rpr.makeelement(qn("w:rFonts"))
        rpr.insert(0, rfonts)
    rfonts.set(qn("w:eastAsia"), font_name)


def _set_paragraph_spacing(paragraph, line_spacing: Pt = LINE_SPACING,
                           space_before: Optional[Pt] = None,
                           space_after: Optional[Pt] = None) -> None:
    """Set paragraph line spacing and spacing before/after."""
    pf = paragraph.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing = line_spacing
    if space_before is not None:
        pf.space_before = space_before
    if space_after is not None:
        pf.space_after = space_after


def _set_page_margins(doc: Document) -> None:
    """Set page margins: top/bottom 2.54cm, left/right 3.17cm."""
    for section in doc.sections:
        section.top_margin = PAGE_MARGIN_TOP
        section.bottom_margin = PAGE_MARGIN_BOTTOM
        section.left_margin = PAGE_MARGIN_LEFT
        section.right_margin = PAGE_MARGIN_RIGHT


def _set_list_indent(paragraph) -> None:
    """Set hanging indent for list items (2 characters)."""
    pf = paragraph.paragraph_format
    pf.first_line_indent = Pt(-14.82)  # negative indent for hanging
    pf.left_indent = HANGING_INDENT


class MarkdownExporter:
    """Convert Markdown text to a formally formatted DOCX document."""

    def __init__(self, font_name: str = "SimSun") -> None:
        self.font_name = font_name

    def export(
        self,
        markdown_text: str,
        output_path: str,
        title: Optional[str] = None,
    ) -> None:
        doc = Document()
        _set_page_margins(doc)

        if title:
            heading = doc.add_heading(title, level=0)
            for run in heading.runs:
                _set_run_font(run, self.font_name, size=TITLE_FONT_SIZE, bold=True)
            _set_paragraph_spacing(heading, space_before=HEADING_SPACE_BEFORE,
                                   space_after=HEADING_SPACE_AFTER)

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
                i = self._process_heading(doc, i, stripped)
                continue

            # Tables
            if "|" in stripped and i + 1 < len(lines) and "---" in lines[i + 1]:
                i = self._process_table(doc, lines, i)
                continue

            # Images
            if (stripped.startswith("![") and "](" in stripped) or stripped.lower().startswith("<img"):
                self._process_image(doc, stripped)
                i += 1
                continue

            # Bullet lists
            if stripped.startswith(("- ", "* ")):
                i = self._process_bullet(doc, i, stripped)
                continue

            # Numbered lists
            match = re.match(r"^(\d+)\.\s+(.*)", stripped)
            if match:
                i = self._process_numbered(doc, i, match.group(2))
                continue

            # Regular paragraph with inline formatting
            self._process_paragraph(doc, stripped)
            i += 1

        doc.save(output_path)

    def _process_heading(self, doc: Document, i: int, stripped: str) -> int:
        level = len(stripped) - len(stripped.lstrip("#"))
        text = stripped.lstrip("#").strip()
        p = doc.add_heading(text, level=min(level, 6))
        for run in p.runs:
            _set_run_font(run, self.font_name, size=TITLE_FONT_SIZE, bold=True)
        _set_paragraph_spacing(p, space_before=HEADING_SPACE_BEFORE,
                               space_after=HEADING_SPACE_AFTER)
        return i + 1

    def _process_paragraph(self, doc: Document, text: str) -> None:
        p = doc.add_paragraph()
        self._add_formatted_text(p, text)
        _set_paragraph_spacing(p)

    def _process_bullet(self, doc: Document, i: int, stripped: str) -> int:
        text = stripped[2:]
        p = doc.add_paragraph(text, style="List Bullet")
        for run in p.runs:
            _set_run_font(run, self.font_name, size=BODY_FONT_SIZE)
        _set_paragraph_spacing(p)
        _set_list_indent(p)
        return i + 1

    def _process_numbered(self, doc: Document, i: int, text: str) -> int:
        p = doc.add_paragraph(text, style="List Number")
        for run in p.runs:
            _set_run_font(run, self.font_name, size=BODY_FONT_SIZE)
        _set_paragraph_spacing(p)
        _set_list_indent(p)
        return i + 1

    def _process_table(self, doc: Document, lines: list[str], start: int) -> int:
        rows: list[list[str]] = []
        i = start
        while i < len(lines) and "|" in lines[i]:
            cells = [c.strip() for c in lines[i].split("|")]
            if cells and not cells[0]:
                cells = cells[1:]
            if cells and not cells[-1]:
                cells = cells[:-1]
            if cells and not self._is_separator_row(cells):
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
                            _set_run_font(run, self.font_name, size=BODY_FONT_SIZE)
                        _set_paragraph_spacing(paragraph)
        return i

    @staticmethod
    def _is_separator_row(cells: list[str]) -> bool:
        return all(re.fullmatch(r":?-+:?", c) is not None for c in cells)

    def _process_image(self, doc: Document, line: str) -> None:
        match = re.match(r"!\[(.*?)\]\((.*?)\)", line.strip())
        if match:
            alt_text, path = match.groups()
            if path == "[MOCK IMAGE]":
                p = doc.add_paragraph()
                p.add_run(f"[图片占位: {alt_text}]")
                _set_run_font(p.runs[0], self.font_name, size=BODY_FONT_SIZE)
                _set_paragraph_spacing(p)
                return
            p = doc.add_paragraph()
            try:
                run = p.add_run()
                run.add_picture(path, width=Inches(5.0))
            except Exception:
                p.add_run(f"[图片未找到或无法读取: {path}]")
                _set_run_font(p.runs[0], self.font_name, size=BODY_FONT_SIZE)
                _set_paragraph_spacing(p)
            return

        img_match = re.match(
            r'<img\s+src="(.*?)"\s+alt="(.*?)"(?:\s+width="(.*?)")?\s*/?>',
            line.strip(),
            re.IGNORECASE,
        )
        if img_match:
            path, alt_text, width = img_match.groups()
            p = doc.add_paragraph()
            try:
                run = p.add_run()
                kw = {}
                if width:
                    try:
                        kw["width"] = Inches(float(width))
                    except ValueError:
                        pass
                run.add_picture(path, **kw)
            except Exception:
                p.add_run(f"[图片未找到或无法读取: {path}]")
                _set_run_font(p.runs[0], self.font_name, size=BODY_FONT_SIZE)
                _set_paragraph_spacing(p)

    def _add_formatted_text(self, paragraph, text: str) -> None:
        parts = re.split(r"(\*\*.*?\*\*|\*.*?\*)", text)
        for part in parts:
            bold = part.startswith("**") and part.endswith("**")
            italic = part.startswith("*") and part.endswith("*") and not bold
            if bold:
                text_content = part[2:-2]
            elif italic:
                text_content = part[1:-1]
            else:
                text_content = part
            run = paragraph.add_run(text_content)
            _set_run_font(run, self.font_name, size=BODY_FONT_SIZE,
                          bold=bold, italic=italic)

"""Extract document outline and section context from Markdown."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


@dataclass
class OutlineNode:
    level: int
    text: str
    line: int
    placeholder_names: list[str]


def extract_document_outline(template_text: str) -> list[OutlineNode]:
    """Extract heading hierarchy and associate placeholders with their nearest heading."""
    lines = template_text.splitlines()
    outline: list[OutlineNode] = []
    placeholder_re = re.compile(r"\{%\s*(\w+)")
    last_heading_idx = -1

    for i, line in enumerate(lines):
        match = re.match(r"^(#{1,6})\s+(.+)$", line)
        if match:
            level = len(match.group(1))
            text = match.group(2).strip()
            outline.append(
                OutlineNode(
                    level=level,
                    text=text,
                    line=i,
                    placeholder_names=[],
                )
            )
            last_heading_idx = len(outline) - 1
            continue

        for m in placeholder_re.finditer(line):
            if last_heading_idx >= 0:
                outline[last_heading_idx].placeholder_names.append(m.group(1))

    return outline


def build_llm_context(
    template_text: str,
    placeholder_name: str,
    prior_results: dict[str, Any],
) -> dict[str, Any]:
    """Build rich context for LLM filler including outline and rendered results."""
    outline = extract_document_outline(template_text)

    # Find which section this placeholder belongs to
    section_title = ""
    for node in outline:
        if placeholder_name in node.placeholder_names:
            section_title = node.text
            break

    # Build document outline as markdown
    outline_lines = []
    for node in outline:
        indent = "  " * (node.level - 1)
        marker = "●" if placeholder_name in node.placeholder_names else "○"
        outline_lines.append(f"{indent}{marker} {node.text}")
    outline_text = "\n".join(outline_lines)

    # Build rendered results context
    rendered_context = []
    for name, result in prior_results.items():
        text = str(result)[:500]
        rendered_context.append(f"### [{name}]\n{text}")

    return {
        "section_title": section_title,
        "document_outline": outline_text,
        "rendered_results": "\n\n".join(rendered_context),
    }

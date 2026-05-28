"""Template parser that extracts placeholders from Markdown templates."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from report_agent.core.patterns import find_placeholders, param_re, placeholder_re
from report_agent.exceptions import ReportGenerationError


@dataclass(frozen=True)
class Placeholder:
    """Represents a single {% ... %} placeholder found in a template."""

    node_id: str
    params: dict[str, str]
    default: Optional[str]
    raw: str
    context_before: str = ""
    context_after: str = ""


class TemplateParser:
    """Parse and render templates using {% node_id %} placeholder syntax."""

    _placeholder_re = placeholder_re
    _default_re = re.compile(r"\|\s*default\(([\"'])(.*?)\1\)\s*$")
    _param_re = param_re

    def __init__(self, template_text: str) -> None:
        self.template_text = template_text

    def parse(self, context_lines: int = 3) -> list[Placeholder]:
        """Extract all placeholders, parse parameters and defaults, deduplicate by node_id.

        Args:
            context_lines: Number of lines before/after the placeholder to capture as context.
        """
        seen: set[str] = set()
        placeholders: list[Placeholder] = []
        lines = self.template_text.splitlines()

        for match in find_placeholders(self.template_text):
            raw = match.raw
            inner = match.inner

            node_id, params, default = self._parse_inner(inner)
            if node_id and node_id not in seen:
                seen.add(node_id)
                # Extract context: find which line the match is on
                before = self._get_context(match.start, lines, context_lines, direction="before")
                after = self._get_context(match.end, lines, context_lines, direction="after")
                placeholders.append(
                    Placeholder(
                        node_id=node_id,
                        params=params,
                        default=default,
                        raw=raw,
                        context_before=before,
                        context_after=after,
                    )
                )

        return placeholders

    @staticmethod
    def _get_context(pos: int, lines: list[str], n: int, direction: str) -> str:
        """Get n lines before or after a character position."""
        # Find which line the position falls on
        cumulative = 0
        target_line = 0
        for i, line in enumerate(lines):
            line_end = cumulative + len(line) + 1  # +1 for newline
            if cumulative <= pos < line_end:
                target_line = i
                break
            cumulative = line_end

        if direction == "before":
            start = max(0, target_line - n)
            return "\n".join(lines[start:target_line])
        end = min(len(lines), target_line + n + 1)
        return "\n".join(lines[target_line + 1:end])

    def render(self, results: dict[str, dict]) -> str:
        """Replace each {% ... %} occurrence with the corresponding node result."""
        text = self.template_text
        # Process in reverse so earlier replacements don't shift positions
        for match in reversed(find_placeholders(text)):
            raw = match.raw
            inner = match.inner

            node_id, _params, default = self._parse_inner(inner)
            if not node_id:
                continue

            if node_id in results and "result" in results[node_id]:
                replacement = str(results[node_id]["result"])
            elif default is not None:
                replacement = default
            else:
                continue

            text = text[: match.start] + replacement + text[match.end :]

        return text

    def _parse_inner(self, inner: str) -> tuple[str, dict[str, str], Optional[str]]:
        """Parse the inner content of a {% ... %} block.

        Returns (node_id, params, default).
        """
        # Extract default value if present
        default: Optional[str] = None
        default_match = self._default_re.search(inner)
        if default_match:
            default = default_match.group(2)
            inner = inner[: default_match.start()] + inner[default_match.end() :]

        # Extract parameters
        params: dict[str, str] = {}
        for param_match in self._param_re.finditer(inner):
            key = param_match.group(1)
            value = param_match.group(3)
            params[key] = value

        # Remove parameters from inner text to isolate node_id
        node_spec = self._param_re.sub("", inner)
        parts = node_spec.strip().split()
        node_id = parts[0] if parts else ""
        if not node_id:
            raise ReportGenerationError(f"占位符缺少 node_id: {inner!r}")

        return node_id, params, default

"""Template parser that extracts placeholders from Markdown templates."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Placeholder:
    """Represents a single {% ... %} placeholder found in a template."""

    node_id: str
    params: dict[str, str]
    default: Optional[str]
    raw: str


class TemplateParser:
    """Parse and render templates using {% node_id %} placeholder syntax."""

    _placeholder_re = re.compile(r"\{%\s*(.*?)\s*%\}", re.DOTALL)
    _default_re = re.compile(r"\|\s*default\(([\"'])(.*?)\1\)\s*$")
    _param_re = re.compile(r"""(\w+)=(["'])(.*?)\2""")

    def __init__(self, template_text: str) -> None:
        self.template_text = template_text

    def parse(self) -> list[Placeholder]:
        """Extract all placeholders, parse parameters and defaults, deduplicate by node_id."""
        seen: set[str] = set()
        placeholders: list[Placeholder] = []

        for match in self._placeholder_re.finditer(self.template_text):
            raw = match.group(0)
            inner = match.group(1)

            node_id, params, default = self._parse_inner(inner)
            if node_id and node_id not in seen:
                seen.add(node_id)
                placeholders.append(
                    Placeholder(
                        node_id=node_id,
                        params=params,
                        default=default,
                        raw=raw,
                    )
                )

        return placeholders

    def render(self, results: dict[str, dict]) -> str:
        """Replace each {% ... %} occurrence with the corresponding node result."""

        def _replacer(match: re.Match[str]) -> str:
            raw = match.group(0)
            inner = match.group(1)

            node_id, _params, default = self._parse_inner(inner)
            if not node_id:
                return raw

            if node_id in results and "result" in results[node_id]:
                return str(results[node_id]["result"])

            if default is not None:
                return default

            return raw

        return self._placeholder_re.sub(_replacer, self.template_text)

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

        return node_id, params, default

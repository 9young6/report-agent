"""Shared regex patterns for template parsing and compilation."""
from __future__ import annotations

import re
from dataclasses import dataclass

# Matches key="value" or key='value' parameters inside placeholders
param_re = re.compile(r"""(\w+)=(["'])(.*?)\2""")


@dataclass(frozen=True)
class PlaceholderMatch:
    """Result from find_placeholders() — mimics a regex match object."""

    raw: str
    inner: str
    start: int
    end: int

    def group(self, n: int) -> str:
        if n == 0:
            return self.raw
        if n == 1:
            return self.inner
        raise IndexError(f"No group {n}")


def find_placeholders(text: str) -> list[PlaceholderMatch]:
    """Find top-level {% ... %} placeholders, handling nested {% %}.

    This is a nesting-aware scanner: if a placeholder contains another
    ``{%`` / ``%}`` pair inside its attributes (e.g.  ``source="{% ref %}"``),
    the *outer* placeholder is returned and the inner one is ignored.
    """
    results: list[PlaceholderMatch] = []
    i = 0
    while i < len(text) - 1:
        if text[i : i + 2] == "{%":
            start = i
            depth = 1
            j = i + 2
            while j < len(text) - 1 and depth > 0:
                if text[j : j + 2] == "{%":
                    depth += 1
                    j += 2
                elif text[j : j + 2] == "%}":
                    depth -= 1
                    j += 2
                else:
                    j += 1
            if depth == 0:
                end = j
                raw = text[start:end]
                inner = raw[2:-2].strip()
                results.append(PlaceholderMatch(raw=raw, inner=inner, start=start, end=end))
            i = j
        else:
            i += 1
    return results


# Legacy regex kept for consumers that only need param extraction.
placeholder_re = re.compile(r"\{%\s*(.*?)\s*%}", re.DOTALL)

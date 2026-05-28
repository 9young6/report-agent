"""Typed result wrapper for filler outputs."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class FillerResult:
    """Typed result stored on the data bus.

    *value* holds the structured data (DataFrame, dict, str, etc.).
    *mime_type* tells consumers what kind of data it is.
    *meta* carries metadata (query, row count, source path, etc.).
    """

    value: Any
    mime_type: str
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def is_dataframe(self) -> bool:
        return self.mime_type == "application/vnd.dataframe"

    @property
    def is_text(self) -> bool:
        return self.mime_type in ("text/markdown", "text/plain", "application/json")

    @property
    def is_image(self) -> bool:
        return self.mime_type in ("image/png", "image/svg+xml")

    def as_dataframe(self):
        import pandas as pd

        if self.is_dataframe:
            return self.value
        raise TypeError(f"Result is {self.mime_type}, not a DataFrame")

    def as_text(self) -> str:
        if self.is_text:
            return str(self.value)
        raise TypeError(f"Result is {self.mime_type}, not text")

    def as_image_path(self) -> str:
        if self.is_image:
            return str(self.value)
        raise TypeError(f"Result is {self.mime_type}, not an image path")

    def __str__(self) -> str:
        if self.is_text:
            return str(self.value)
        if self.is_dataframe:
            return self.value.to_markdown(index=False)
        if self.is_image:
            return f"![image]({self.value})"
        return str(self.value)

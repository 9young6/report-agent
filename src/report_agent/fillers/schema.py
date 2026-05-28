"""Self-describing schema for filler configuration."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class FieldSchema:
    """Schema for a single config field."""

    name: str
    field_type: str  # string, text, number, select, boolean, json, list
    label: str
    description: str = ""
    default: Any = None
    required: bool = False
    options: list[dict[str, str]] = field(default_factory=list)
    placeholder: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "type": self.field_type,
            "label": self.label,
            "description": self.description,
            "default": self.default,
            "required": self.required,
            "options": self.options,
            "placeholder": self.placeholder,
        }

"""Filler registry with decorator-based plugin system."""
from __future__ import annotations

from typing import Any, Type

from report_agent.fillers.base import BaseFiller


class FillerRegistry:
    """Global registry mapping filler type names to their classes."""

    _fillers: dict[str, Type[BaseFiller]] = {}

    @classmethod
    def register(cls, name: str):
        """Decorator to register a filler class under *name*."""
        def decorator(filler_cls: Type[BaseFiller]) -> Type[BaseFiller]:
            if name in cls._fillers:
                raise ValueError(f"Filler type '{name}' already registered")
            cls._fillers[name] = filler_cls
            return filler_cls
        return decorator

    @classmethod
    def create(cls, name: str, generator) -> BaseFiller:
        if name not in cls._fillers:
            raise ValueError(
                f"Unknown filler type: '{name}'. "
                f"Available: {list(cls._fillers.keys())}"
            )
        return cls._fillers[name](generator)

    @classmethod
    def list(cls) -> list[str]:
        return sorted(cls._fillers.keys())

    @classmethod
    def get_schema(cls, name: str) -> dict[str, Any]:
        if name not in cls._fillers:
            raise ValueError(f"Unknown filler type: '{name}'")
        return cls._fillers[name].get_schema()

    @classmethod
    def list_schemas(cls) -> list[dict[str, Any]]:
        return [f.get_schema() for f in cls._fillers.values()]


register_filler = FillerRegistry.register

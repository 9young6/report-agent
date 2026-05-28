"""Base filler abstraction."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

from report_agent.fillers.schema import FieldSchema

if TYPE_CHECKING:
    from report_agent.generator import ReportGenerator


class BaseFiller(ABC):
    """Abstract base for all report filling capabilities."""

    SCHEMA: list[FieldSchema] = []
    META: dict[str, Any] = {"label": "", "description": "", "color": "#A8A29E"}

    def __init__(self, generator: ReportGenerator) -> None:
        self.generator = generator

    @abstractmethod
    async def fill(self, name: str, config: dict) -> str:
        """Fill a single placeholder and return the text result."""
        ...

    @classmethod
    def get_schema(cls) -> dict[str, Any]:
        type_name = cls.__name__.lower().replace("filler", "")
        return {
            "type": type_name,
            "meta": cls.META,
            "fields": [f.to_dict() for f in cls.SCHEMA],
        }

    def resolve_data_source(self, config: dict[str, Any], placeholder_name: str) -> Any:
        """Resolve a data source for this filler.

        Supports upstream references ({% name %}), file paths, and SQL queries.
        Returns a pandas DataFrame or None.
        """
        from report_agent.fillers.data_source import resolve_data_source

        return resolve_data_source(
            config=config,
            results=self.generator._results,
            placeholder_name=placeholder_name,
        )

"""Base filler abstraction."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from report_agent.generator import ReportGenerator


class BaseFiller(ABC):
    """Abstract base for all report filling capabilities."""

    def __init__(self, generator: ReportGenerator) -> None:
        self.generator = generator

    @abstractmethod
    async def fill(self, name: str, config: dict) -> str:
        """Fill a single placeholder and return the text result."""
        ...

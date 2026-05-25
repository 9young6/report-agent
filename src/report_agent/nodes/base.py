"""Abstract base class for all workflow nodes."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BaseNode(ABC):
    """Abstract base class for all report generation workflow nodes.

    Each concrete node type must implement :meth:`execute`, which receives
    outputs from upstream nodes and produces its own output dict.
    """

    def __init__(self, node_id: str, config: dict[str, Any]) -> None:
        """Initialise the node.

        Args:
            node_id: Unique identifier for this node instance.
            config: Arbitrary keyword configuration for the node.
        """
        self.node_id = node_id
        self.config = config

    @abstractmethod
    async def execute(self, inputs: dict[str, Any]) -> dict[str, Any]:
        """Execute the node's logic.

        Args:
            inputs: Mapping from upstream node IDs to their output dicts.

        Returns:
            A dictionary containing at least a ``"result"`` key.
        """
        ...

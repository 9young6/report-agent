"""Node registry and decorator for dynamic node type registration."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Type

if TYPE_CHECKING:
    from report_agent.nodes.base import BaseNode


class NodeRegistry:
    """Registry mapping node type names to their concrete classes."""

    def __init__(self) -> None:
        self._nodes: dict[str, Type[BaseNode]] = {}

    def register(
        self, name: str, cls: Type[BaseNode] | None = None
    ) -> Type[BaseNode] | Any:
        """Register a node class under *name*.

        Can be used as a decorator::

            @registry.register("my_type")
            class MyNode(BaseNode): ...

        Or called directly::

            registry.register("my_type", MyNode)

        Args:
            name: The type name used in workflow configuration files.
            cls: A concrete subclass of :class:`BaseNode`, or ``None`` when
                 used as a decorator.

        Returns:
            The registered class when called directly, or a decorator
            function when *cls* is ``None``.

        Raises:
            ValueError: If *name* has already been registered.
        """

        def _decorator(klass: Type[BaseNode]) -> Type[BaseNode]:
            if name in self._nodes:
                raise ValueError(f"Node type '{name}' is already registered")
            self._nodes[name] = klass
            return klass

        if cls is not None:
            return _decorator(cls)
        return _decorator

    def create(self, name: str, node_id: str, config: dict[str, Any]) -> BaseNode:
        """Instantiate a registered node type.

        Args:
            name: The registered type name.
            node_id: Unique identifier for the new instance.
            config: Configuration dict passed to the node constructor.

        Returns:
            An instance of the registered node class.

        Raises:
            ValueError: If *name* has not been registered.
        """
        if name not in self._nodes:
            raise ValueError(f"Unknown node type: '{name}'")
        cls = self._nodes[name]
        return cls(node_id=node_id, config=config)

    def list_nodes(self) -> list[str]:
        """Return a sorted list of all registered type names."""
        return sorted(self._nodes.keys())


def register_node(name: str) -> Any:
    """Decorator that registers a :class:`BaseNode` subclass with the global registry.

    Usage::

        @register_node("my_type")
        class MyNode(BaseNode):
            ...
    """

    def decorator(cls: Type[BaseNode]) -> Type[BaseNode]:
        registry.register(name, cls)
        return cls

    return decorator


# Global singleton registry
registry = NodeRegistry()

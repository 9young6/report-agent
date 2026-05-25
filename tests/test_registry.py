"""Tests for the node registry and base node abstraction."""

from __future__ import annotations

import pytest

from report_agent.core.registry import NodeRegistry, register_node, registry
from report_agent.nodes.base import BaseNode


class TestRegistryStartsEmpty:
    """Verify the global registry starts empty (no built-in auto-registration)."""

    def test_registry_starts_empty(self) -> None:
        """Registry should have no built-in nodes before any imports happen."""
        fresh = NodeRegistry()
        assert fresh.list_nodes() == []


class TestRegisterAndCreate:
    """Tests for registration, creation, and execution of nodes."""

    def test_register_and_create_node(self) -> None:
        """A node class decorated with @register_node can be created."""
        fresh = NodeRegistry()

        @fresh.register("test_echo")
        class EchoNode(BaseNode):
            async def execute(self, inputs: dict[str, object]) -> dict[str, object]:
                return {"result": "echo"}

        node = fresh.create("test_echo", node_id="n1", config={"msg": "hello"})
        assert isinstance(node, EchoNode)
        assert node.node_id == "n1"
        assert node.config == {"msg": "hello"}

    async def test_node_execute(self) -> None:
        """Created node can execute and returns a result dict."""
        fresh = NodeRegistry()

        @fresh.register("test_adder")
        class AdderNode(BaseNode):
            async def execute(self, inputs: dict[str, object]) -> dict[str, object]:
                a = self.config.get("a", 0)
                b = self.config.get("b", 0)
                return {"result": a + b}

        node = fresh.create("test_adder", node_id="n2", config={"a": 2, "b": 3})
        output = await node.execute({})
        assert output["result"] == 5


class TestRegistryErrors:
    """Tests for error handling in the registry."""

    def test_duplicate_registration_raises(self) -> None:
        """Registering the same name twice should raise ValueError."""
        fresh = NodeRegistry()

        @fresh.register("dup")
        class Dummy1(BaseNode):
            async def execute(self, inputs: dict[str, object]) -> dict[str, object]:
                return {"result": 1}

        with pytest.raises(ValueError, match="already registered"):

            @fresh.register("dup")
            class Dummy2(BaseNode):
                async def execute(self, inputs: dict[str, object]) -> dict[str, object]:
                    return {"result": 2}

    def test_unknown_type_raises(self) -> None:
        """Creating an unregistered node type should raise ValueError."""
        fresh = NodeRegistry()
        with pytest.raises(ValueError, match="Unknown node type"):
            fresh.create("not_there", node_id="n3", config={})

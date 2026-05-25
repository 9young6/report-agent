"""Tests for the DAG scheduler."""

from __future__ import annotations

import pytest

from report_agent.core.config import EdgeConfig, NodeConfig, WorkflowConfig
from report_agent.core.registry import registry
from report_agent.core.scheduler import DAGScheduler
from report_agent.nodes.base import BaseNode


@pytest.fixture(scope="module", autouse=True)
def _register_test_nodes():
    """Register simple test node types for scheduler tests."""

    @registry.register("test_echo")
    class EchoNode(BaseNode):
        async def execute(self, inputs: dict[str, object]) -> dict[str, object]:
            return {"result": self.config.get("msg", "")}

    @registry.register("test_append")
    class AppendNode(BaseNode):
        async def execute(self, inputs: dict[str, object]) -> dict[str, object]:
            prev = list(inputs.values())[0]["result"] if inputs else ""
            return {"result": prev + self.config.get("suffix", "")}

    @registry.register("test_concat")
    class ConcatNode(BaseNode):
        async def execute(self, inputs: dict[str, object]) -> dict[str, object]:
            parts = [inputs[k]["result"] for k in sorted(inputs.keys())]
            return {"result": "".join(parts)}

    yield

    # Cleanup so we don't leak test nodes into other test modules.
    for name in ("test_echo", "test_append", "test_concat"):
        registry._nodes.pop(name, None)


async def test_empty_workflow() -> None:
    """An empty workflow should return an empty dict."""
    config = WorkflowConfig(nodes=[], edges=[])
    scheduler = DAGScheduler(config)
    results = await scheduler.run()
    assert results == {}


async def test_single_node() -> None:
    """A workflow with a single node and no edges."""
    config = WorkflowConfig(
        nodes=[NodeConfig(id="a", type="test_echo", config={"msg": "hello"})],
        edges=[],
    )
    scheduler = DAGScheduler(config)
    results = await scheduler.run()
    assert results == {"a": {"result": "hello"}}


async def test_linear_pipeline() -> None:
    """a -> b -> c sequential execution."""
    config = WorkflowConfig(
        nodes=[
            NodeConfig(id="a", type="test_echo", config={"msg": "A"}),
            NodeConfig(id="b", type="test_append", config={"suffix": "B"}),
            NodeConfig(id="c", type="test_append", config={"suffix": "C"}),
        ],
        edges=[
            EdgeConfig(**{"from": "a", "to": "b"}),
            EdgeConfig(**{"from": "b", "to": "c"}),
        ],
    )
    scheduler = DAGScheduler(config)
    results = await scheduler.run()
    assert results["a"]["result"] == "A"
    assert results["b"]["result"] == "AB"
    assert results["c"]["result"] == "ABC"


async def test_parallel_branches() -> None:
    """a -> b and a -> c in parallel."""
    config = WorkflowConfig(
        nodes=[
            NodeConfig(id="a", type="test_echo", config={"msg": "X"}),
            NodeConfig(id="b", type="test_append", config={"suffix": "B"}),
            NodeConfig(id="c", type="test_append", config={"suffix": "C"}),
        ],
        edges=[
            EdgeConfig(**{"from": "a", "to": "b"}),
            EdgeConfig(**{"from": "a", "to": "c"}),
        ],
    )
    scheduler = DAGScheduler(config)
    results = await scheduler.run()
    assert results["a"]["result"] == "X"
    assert results["b"]["result"] == "XB"
    assert results["c"]["result"] == "XC"


async def test_diamond_pipeline() -> None:
    """a -> b, a -> c, b -> d, c -> d. d should receive both b and c outputs."""
    config = WorkflowConfig(
        nodes=[
            NodeConfig(id="a", type="test_echo", config={"msg": "A"}),
            NodeConfig(id="b", type="test_append", config={"suffix": "B"}),
            NodeConfig(id="c", type="test_append", config={"suffix": "C"}),
            NodeConfig(id="d", type="test_concat"),
        ],
        edges=[
            EdgeConfig(**{"from": "a", "to": "b"}),
            EdgeConfig(**{"from": "a", "to": "c"}),
            EdgeConfig(**{"from": "b", "to": "d"}),
            EdgeConfig(**{"from": "c", "to": "d"}),
        ],
    )
    scheduler = DAGScheduler(config)
    results = await scheduler.run()
    assert results["a"]["result"] == "A"
    assert results["b"]["result"] == "AB"
    assert results["c"]["result"] == "AC"
    assert results["d"]["result"] == "ABAC"


def test_missing_dependency_raises() -> None:
    """Edge referencing a non-existent node should raise ValueError in scheduler ctor."""
    # Bypass Pydantic validation so the scheduler itself must catch the error.
    config = WorkflowConfig.model_construct(
        nodes=[NodeConfig(id="a", type="test_echo", config={"msg": "hello"})],
        edges=[EdgeConfig(**{"from": "a", "to": "missing"})],
    )
    with pytest.raises(ValueError, match="non-existent"):
        DAGScheduler(config)


def test_cycle_raises() -> None:
    """Cycle in the graph should raise ValueError in scheduler ctor."""
    config = WorkflowConfig(
        nodes=[
            NodeConfig(id="a", type="test_echo"),
            NodeConfig(id="b", type="test_echo"),
        ],
        edges=[
            EdgeConfig(**{"from": "a", "to": "b"}),
            EdgeConfig(**{"from": "b", "to": "a"}),
        ],
    )
    with pytest.raises(ValueError, match="Cycle"):
        DAGScheduler(config)

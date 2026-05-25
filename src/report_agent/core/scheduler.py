"""DAG scheduler with topological ordering and parallel execution."""

from __future__ import annotations

import asyncio
from typing import Any

import networkx as nx

from report_agent.core.config import NodeConfig, WorkflowConfig
from report_agent.core.registry import registry


class DAGScheduler:
    """Execute a workflow DAG in topological order, parallelising independent nodes."""

    def __init__(self, config: WorkflowConfig) -> None:
        self.config = config
        self.graph = nx.DiGraph()
        self._node_configs: dict[str, NodeConfig] = {}

        for node in config.nodes:
            self.graph.add_node(node.id)
            self._node_configs[node.id] = node

        for edge in config.edges:
            if edge.from_node not in self.graph:
                raise ValueError(
                    f"Edge references non-existent source node: {edge.from_node}"
                )
            if edge.to_node not in self.graph:
                raise ValueError(
                    f"Edge references non-existent target node: {edge.to_node}"
                )
            self.graph.add_edge(edge.from_node, edge.to_node)

        if not nx.is_directed_acyclic_graph(self.graph):
            raise ValueError("Cycle detected in workflow graph")

    async def run(self) -> dict[str, dict[str, Any]]:
        """Execute the workflow and return a mapping from node_id to output dict."""
        results: dict[str, dict[str, Any]] = {}
        remaining = set(self.graph.nodes)
        completed = set()

        while remaining:
            ready = [
                node_id
                for node_id in remaining
                if all(pred in completed for pred in self.graph.predecessors(node_id))
            ]

            if not ready:
                raise RuntimeError("Deadlock detected: no ready nodes but nodes remain")

            tasks = [self._run_node(node_id, results) for node_id in ready]
            outputs = await asyncio.gather(*tasks, return_exceptions=True)

            for node_id, output in zip(ready, outputs):
                if isinstance(output, Exception):
                    raise RuntimeError(f"Node '{node_id}' failed: {output}")
                results[node_id] = output
                completed.add(node_id)
                remaining.remove(node_id)

        return results

    async def _run_node(
        self, node_id: str, results: dict[str, dict[str, Any]]
    ) -> dict[str, Any]:
        """Instantiate and execute a single node."""
        node_config = self._node_configs[node_id]
        inputs = {
            pred_id: results[pred_id]
            for pred_id in self.graph.predecessors(node_id)
        }
        node = registry.create(node_config.type, node_id, node_config.config)
        return await node.execute(inputs)

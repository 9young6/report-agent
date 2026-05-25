"""Pydantic v2 configuration models for the report generation agent."""

from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class NodeConfig(BaseModel):
    """Configuration for a single workflow node."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1, pattern=r"^[\w_]+$")
    type: str = Field(..., min_length=1)
    config: dict[str, Any] = Field(default_factory=dict)
    prompt_template: Optional[str] = None


class EdgeConfig(BaseModel):
    """Configuration for a directed edge between two nodes."""

    model_config = ConfigDict(extra="forbid")

    from_node: str = Field(..., alias="from")
    to_node: str = Field(..., alias="to")
    condition: Optional[str] = None


class WorkflowConfig(BaseModel):
    """Top-level workflow configuration containing nodes and edges."""

    model_config = ConfigDict(extra="forbid")

    nodes: list[NodeConfig]
    edges: list[EdgeConfig] = Field(default_factory=list)

    @model_validator(mode="after")
    def _check_unique_node_ids(self) -> "WorkflowConfig":
        """Ensure node IDs are unique within the workflow."""
        ids = [node.id for node in self.nodes]
        seen = set()
        for node_id in ids:
            if node_id in seen:
                raise ValueError(f"Duplicate node ID: {node_id}")
            seen.add(node_id)
        return self

    @model_validator(mode="after")
    def _check_edge_references(self) -> "WorkflowConfig":
        """Ensure all edge references point to existing node IDs."""
        node_ids = {node.id for node in self.nodes}
        for edge in self.edges:
            if edge.from_node not in node_ids:
                raise ValueError(
                    f"Edge references non-existent source node: {edge.from_node}"
                )
            if edge.to_node not in node_ids:
                raise ValueError(
                    f"Edge references non-existent target node: {edge.to_node}"
                )
        return self

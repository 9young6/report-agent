"""Tests for Pydantic configuration models."""

import pytest
from pydantic import ValidationError

from report_agent.core.config import NodeConfig, EdgeConfig, WorkflowConfig


def test_load_minimal_workflow():
    """Load a workflow with 1 node, 0 edges."""
    data = {
        "nodes": [
            {"id": "node_1", "type": "input"}
        ]
    }
    wf = WorkflowConfig.model_validate(data)
    assert len(wf.nodes) == 1
    assert wf.nodes[0].id == "node_1"
    assert wf.nodes[0].type == "input"
    assert wf.edges == []


def test_node_with_prompt_template():
    """Load a node that has prompt_template set."""
    data = {
        "nodes": [
            {
                "id": "gen_node",
                "type": "llm",
                "prompt_template": "Generate a report for {{ topic }}"
            }
        ]
    }
    wf = WorkflowConfig.model_validate(data)
    assert wf.nodes[0].prompt_template == "Generate a report for {{ topic }}"


def test_edge_validation():
    """Load a workflow with 2 nodes and 1 edge."""
    data = {
        "nodes": [
            {"id": "node_a", "type": "retrieve"},
            {"id": "node_b", "type": "generate"}
        ],
        "edges": [
            {"from": "node_a", "to": "node_b"}
        ]
    }
    wf = WorkflowConfig.model_validate(data)
    assert len(wf.edges) == 1
    assert wf.edges[0].from_node == "node_a"
    assert wf.edges[0].to_node == "node_b"


def test_missing_node_reference_raises():
    """Edge references non-existent node → should raise ValidationError."""
    data = {
        "nodes": [
            {"id": "node_a", "type": "retrieve"}
        ],
        "edges": [
            {"from": "node_a", "to": "missing_node"}
        ]
    }
    with pytest.raises(ValidationError):
        WorkflowConfig.model_validate(data)


def test_duplicate_node_id_raises():
    """Two nodes with same ID → should raise ValidationError."""
    data = {
        "nodes": [
            {"id": "same_id", "type": "retrieve"},
            {"id": "same_id", "type": "generate"}
        ]
    }
    with pytest.raises(ValidationError):
        WorkflowConfig.model_validate(data)

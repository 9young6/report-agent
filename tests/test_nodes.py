"""Tests for built-in workflow nodes."""

from __future__ import annotations

import json
import sqlite3
import tempfile
from pathlib import Path

import httpx
import pandas as pd
import pytest
import respx

import report_agent.nodes  # noqa: F401  # trigger node registration
from report_agent.core.registry import registry


# ---------------------------------------------------------------------------
# RAGNode
# ---------------------------------------------------------------------------
class TestRAGNode:
    @respx.mock
    async def test_execute(self):
        url = "https://ragflow.example.com/api/retrieval"
        route = respx.post(url).mock(
            return_value=httpx.Response(
                200,
                json={
                    "data": {
                        "chunks": [
                            {"content": "Python is great", "score": 0.95},
                            {"content": "Async programming", "score": 0.87},
                        ]
                    }
                },
            )
        )

        node = registry.create(
            "rag",
            node_id="rag_1",
            config={
                "query": "python async",
                "endpoint": "https://ragflow.example.com",
                "api_key": "test-key",
                "dataset_id": "ds-123",
                "top_k": 5,
            },
        )
        result = await node.execute(inputs={})

        assert route.called
        assert "result" in result
        assert "chunks" in result
        assert "Python is great" in result["result"]
        assert "Async programming" in result["result"]
        assert "[相似度 0.95] Python is great" in result["result"]
        assert len(result["chunks"]) == 2


# ---------------------------------------------------------------------------
# CalcNode
# ---------------------------------------------------------------------------
class TestCalcNode:
    async def test_execute_with_csv(self, tmp_path: Path):
        csv_path = tmp_path / "data.csv"
        df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
        df.to_csv(csv_path, index=False)

        node = registry.create(
            "calc",
            node_id="calc_1",
            config={
                "source": str(csv_path),
                "expression": "df['a'].sum()",
            },
        )
        result = await node.execute(inputs={})
        assert result["result"] == 6

    async def test_execute_with_excel(self, tmp_path: Path):
        excel_path = tmp_path / "data.xlsx"
        df = pd.DataFrame({"a": [10, 20, 30], "b": [4, 5, 6]})
        df.to_excel(excel_path, index=False)

        node = registry.create(
            "calc",
            node_id="calc_2",
            config={
                "source": str(excel_path),
                "expression": "df['a'].sum()",
            },
        )
        result = await node.execute(inputs={})
        assert result["result"] == 60

    async def test_execute_with_sql(self, tmp_path: Path):
        db_path = tmp_path / "test.db"
        conn = sqlite3.connect(str(db_path))
        conn.execute("CREATE TABLE nums (value INTEGER)")
        conn.execute("INSERT INTO nums VALUES (1), (2), (3)")
        conn.commit()
        conn.close()

        node = registry.create(
            "calc",
            node_id="calc_3",
            config={
                "source_type": "sql",
                "connection_string": f"sqlite:///{db_path}",
                "query": "SELECT * FROM nums",
                "expression": "df['value'].sum()",
            },
        )
        result = await node.execute(inputs={})
        assert result["result"] == 6

    async def test_execute_with_inputs(self):
        node = registry.create(
            "calc",
            node_id="calc_4",
            config={
                "expression": "upstream_1 + upstream_2",
            },
        )
        result = await node.execute(
            inputs={
                "upstream_1": {"result": 5},
                "upstream_2": {"result": 10},
            }
        )
        assert result["result"] == 15


# ---------------------------------------------------------------------------
# LLMNode
# ---------------------------------------------------------------------------
class TestLLMNode:
    @respx.mock
    async def test_execute(self):
        url = "http://localhost:8000/v1/chat/completions"
        route = respx.post(url).mock(
            return_value=httpx.Response(
                200,
                json={
                    "choices": [
                        {"message": {"role": "assistant", "content": "Generated report"}}
                    ]
                },
            )
        )

        node = registry.create(
            "llm",
            node_id="llm_1",
            config={
                "endpoint": "http://localhost:8000/v1",
                "api_key": "test-key",
                "model": "gpt-test",
                "temperature": 0.5,
                "max_tokens": 512,
                "system": "You are a report writer",
                "prompt_template": "Write a report about {{ topic }}",
            },
        )
        result = await node.execute(
            inputs={
                "topic_node": {"result": "AI"},
            }
        )

        assert route.called
        assert result["result"] == "Generated report"
        payload = json.loads(route.calls.last.request.content)
        assert payload["temperature"] == 0.5
        assert payload["max_tokens"] == 512
        assert any(
            msg["role"] == "system" and msg["content"] == "You are a report writer"
            for msg in payload["messages"]
        )


# ---------------------------------------------------------------------------
# ConditionNode
# ---------------------------------------------------------------------------
class TestConditionNode:
    async def test_true_branch(self):
        node = registry.create(
            "condition",
            node_id="cond_1",
            config={"expression": "prev > 5"},
        )
        result = await node.execute(inputs={"prev": {"result": 10}})
        assert result["result"] is True

    async def test_false_branch(self):
        node = registry.create(
            "condition",
            node_id="cond_2",
            config={"expression": "prev > 5"},
        )
        result = await node.execute(inputs={"prev": {"result": 3}})
        assert result["result"] is False


# ---------------------------------------------------------------------------
# MergeNode
# ---------------------------------------------------------------------------
class TestMergeNode:
    async def test_merge(self):
        node = registry.create(
            "merge",
            node_id="merge_1",
            config={"template": "{{ node_a }} and {{ node_b }}"},
        )
        result = await node.execute(
            inputs={
                "node_a": {"result": "apple"},
                "node_b": {"result": "banana"},
            }
        )
        assert result["result"] == "apple and banana"

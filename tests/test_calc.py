"""Tests for the safe calculation engine."""

from __future__ import annotations

import pandas as pd
import pytest

from report_agent.core.calc import safe_eval


def test_safe_eval_arithmetic():
    assert safe_eval("2 + 3 * 4") == 14


def test_safe_eval_with_df(tmp_path):
    csv_path = tmp_path / "data.csv"
    df = pd.DataFrame({"col": [1, 2, 3, 4]})
    df.to_csv(csv_path, index=False)
    df = pd.read_csv(csv_path)
    assert safe_eval("df['col'].sum()", {"df": df}) == 10


def test_safe_eval_forbidden_import():
    with pytest.raises((SyntaxError, NameError)):
        safe_eval("__import__('os').system('echo hacked')")


def test_safe_eval_with_upstream():
    assert safe_eval("revenue * 2", {"revenue": 100}) == 200


def test_safe_eval_disallowed_node():
    with pytest.raises(SyntaxError):
        safe_eval("lambda x: x")


def test_safe_eval_blocks_dangerous_methods():
    """safe_eval should block dangerous method calls like to_csv, eval."""
    df = pd.DataFrame({"a": [1, 2, 3]})
    with pytest.raises(SyntaxError, match="Disallowed method"):
        safe_eval("df.to_csv('/tmp/evil.csv')", {"df": df})
    with pytest.raises(SyntaxError, match="Disallowed method"):
        safe_eval("df.eval('a + 1')", {"df": df})


def test_safe_eval_allows_whitelisted_methods():
    """safe_eval should allow safe DataFrame methods."""
    df = pd.DataFrame({"a": [1, 2, 3]})
    assert safe_eval("df['a'].sum()", {"df": df}) == 6
    assert safe_eval("df['a'].mean()", {"df": df}) == 2.0
    assert safe_eval("df.head(2).shape[0]", {"df": df}) == 2

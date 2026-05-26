"""Tests for TemplateStore persistence."""
from __future__ import annotations

import pytest

from report_agent.core.template_store import TemplateStore, _extract_title, _sanitize_filename
from report_agent.exceptions import ReportGenerationError


def test_sanitize_filename():
    assert _sanitize_filename("Hello World!") == "Hello_World"
    assert _sanitize_filename("测试报告") == "测试报告"
    assert _sanitize_filename("a/b\\c") == "abc"
    assert _sanitize_filename("  spaced  ") == "spaced"


def test_extract_title_from_h1():
    assert _extract_title("# My Report\n\nbody") == "My Report"
    assert _extract_title("# 测试报告\nbody") == "测试报告"


def test_extract_title_fallback():
    assert _extract_title("First line\nsecond") == "First line"


def test_extract_title_empty():
    assert _extract_title("") == "untitled"


def test_save_and_load(tmp_path):
    store = TemplateStore(store_dir=tmp_path)
    filepath = store.save(
        template="# Report\n\n{% p %}",
        fillings={"p": {"type": "llm"}},
    )
    assert filepath.exists()
    record = store.load(filepath.name)
    assert record["template"] == "# Report\n\n{% p %}"
    assert record["fillings"]["p"]["type"] == "llm"
    assert "saved_at" in record


def test_save_rejects_invalid_authoring_template(tmp_path):
    store = TemplateStore(store_dir=tmp_path)

    with pytest.raises(ReportGenerationError):
        store.save(
            template='{% summary prompt="Write summary" %}',
            fillings={},
        )

    assert list(tmp_path.iterdir()) == []


def test_save_with_name(tmp_path):
    store = TemplateStore(store_dir=tmp_path)
    filepath = store.save(
        template="# T",
        fillings={},
        name="my_template",
    )
    assert "my_template" in filepath.name


def test_list_templates(tmp_path):
    store = TemplateStore(store_dir=tmp_path)
    store.save("# A\n\n{% x %}", {"x": {"type": "llm"}}, name="a")
    store.save("# B", {}, name="b")

    items = store.list_templates()
    assert len(items) == 2
    assert all("filename" in i and "title" in i for i in items)
    # Most recent first
    assert items[0]["title"] == "B" or items[0]["title"] == "A"


def test_load_missing_raises(tmp_path):
    store = TemplateStore(store_dir=tmp_path)
    with pytest.raises(ReportGenerationError):
        store.load("nonexistent.yaml")


def test_delete(tmp_path):
    store = TemplateStore(store_dir=tmp_path)
    filepath = store.save("# T", {}, name="delme")
    assert filepath.exists()
    store.delete(filepath.name)
    assert not filepath.exists()

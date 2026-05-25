"""Tests for the template parser."""

from __future__ import annotations

from report_agent.core.parser import Placeholder, TemplateParser


def test_parse_simple_placeholders() -> None:
    """Extract node_id from a simple placeholder."""
    text = "Report: {% revenue_search %}"
    parser = TemplateParser(text)
    placeholders = parser.parse()
    assert len(placeholders) == 1
    assert placeholders[0].node_id == "revenue_search"
    assert placeholders[0].params == {}
    assert placeholders[0].default is None


def test_parse_with_params() -> None:
    """Parse placeholders with double and single quoted parameters."""
    text = '{% revenue_search query="hello" top_k=\'3\' %}'
    parser = TemplateParser(text)
    placeholders = parser.parse()
    assert len(placeholders) == 1
    assert placeholders[0].node_id == "revenue_search"
    assert placeholders[0].params == {"query": "hello", "top_k": "3"}


def test_parse_with_default() -> None:
    """Parse placeholder with a default fallback value."""
    text = "{% revenue_search | default('N/A') %}"
    parser = TemplateParser(text)
    placeholders = parser.parse()
    assert len(placeholders) == 1
    assert placeholders[0].node_id == "revenue_search"
    assert placeholders[0].default == "N/A"


def test_parse_no_duplicates() -> None:
    """Same node_id appearing multiple times should yield one Placeholder."""
    text = "{% a %} {% a %}"
    parser = TemplateParser(text)
    placeholders = parser.parse()
    assert len(placeholders) == 1
    assert placeholders[0].node_id == "a"


def test_render() -> None:
    """Replace placeholders with node results."""
    text = "Revenue: {% revenue_search %}"
    parser = TemplateParser(text)
    results = {"revenue_search": {"result": "$1M"}}
    rendered = parser.render(results)
    assert rendered == "Revenue: $1M"


def test_render_with_default() -> None:
    """Missing result with a default should use the default value."""
    text = "Revenue: {% revenue_search | default('N/A') %}"
    parser = TemplateParser(text)
    results: dict[str, dict] = {}
    rendered = parser.render(results)
    assert rendered == "Revenue: N/A"


def test_render_missing_no_default() -> None:
    """Missing result without a default should leave the raw placeholder."""
    text = "Revenue: {% revenue_search %}"
    parser = TemplateParser(text)
    results: dict[str, dict] = {}
    rendered = parser.render(results)
    assert rendered == "Revenue: {% revenue_search %}"


def test_render_multiple_placeholders() -> None:
    """Multiple different placeholders should all be replaced."""
    text = "{% a %} and {% b %}"
    parser = TemplateParser(text)
    results = {
        "a": {"result": "Apple"},
        "b": {"result": "Banana"},
    }
    rendered = parser.render(results)
    assert rendered == "Apple and Banana"

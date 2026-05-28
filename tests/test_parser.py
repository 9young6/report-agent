"""Tests for the template parser."""

from __future__ import annotations

from report_agent.core.parser import TemplateParser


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


def test_parse_context_before_and_after() -> None:
    """Placeholder should capture surrounding context lines."""
    text = (
        "## 第一章\n\n"
        "这是前文内容。\n\n"
        "{% my_placeholder %}\n\n"
        "这是后文内容。\n\n"
        "## 第二章"
    )
    parser = TemplateParser(text)
    placeholders = parser.parse(context_lines=4)
    assert len(placeholders) == 1
    ph = placeholders[0]
    assert ph.node_id == "my_placeholder"
    assert "第一章" in ph.context_before
    assert "这是前文内容" in ph.context_before
    assert "这是后文内容" in ph.context_after
    assert "第二章" in ph.context_after


def test_parse_context_at_start_of_file() -> None:
    """Placeholder near the start should have empty context_before."""
    text = "{% first %}\n\n## Next"
    parser = TemplateParser(text)
    placeholders = parser.parse(context_lines=2)
    assert placeholders[0].context_before == ""
    assert "## Next" in placeholders[0].context_after


def test_parse_context_at_end_of_file() -> None:
    """Placeholder near the end should have empty context_after."""
    text = "## Section\n\n{% last %}"
    parser = TemplateParser(text)
    placeholders = parser.parse(context_lines=2)
    assert "## Section" in placeholders[0].context_before
    assert placeholders[0].context_after == ""


def test_parse_empty_placeholder_raises_report_error():
    """Empty placeholder (no node_id) should raise ReportGenerationError."""
    import pytest
    from report_agent.exceptions import ReportGenerationError

    parser = TemplateParser("{%  %}")
    with pytest.raises(ReportGenerationError, match="node_id"):
        parser.parse()


def test_placeholder_match_start_end_are_ints():
    """PlaceholderMatch.start and .end must be ints, not methods."""
    from report_agent.core.patterns import PlaceholderMatch, find_placeholders

    matches = find_placeholders("before {% foo %} after")
    assert len(matches) == 1
    m = matches[0]
    # .start and .end should be ints (dataclass fields), not methods
    assert isinstance(m.start, int), f"Expected int, got {type(m.start)}"
    assert isinstance(m.end, int), f"Expected int, got {type(m.end)}"
    assert m.start == 7
    assert m.end == 16
    # group() still works
    assert m.group(0) == "{% foo %}"
    assert m.group(1) == "foo"

"""Tests for Markdown authoring template compilation."""
from __future__ import annotations

from report_agent.core.template_compiler import TemplateCompiler


def _messages(result, level: str) -> list[str]:
    return [item.message for item in result.diagnostics if item.level == level]


def test_compile_inline_llm_placeholder():
    compiler = TemplateCompiler()
    template = '# Report\n\n{% summary type="llm" prompt="Write summary" system_prompt="Formal" %}\n'

    result = compiler.compile(template)

    assert result.has_errors is False
    assert result.compiled_template == "# Report\n\n{% summary %}\n"
    assert result.compiled_fillings["summary"] == {
        "type": "llm",
        "prompt": "Write summary",
        "system_prompt": "Formal",
        "max_prompt_length": 10000,
        "context_mode": "none",
    }
    assert result.bindings["summary"]["block"] is None


def test_compile_inline_params_without_type_reports_missing_type():
    compiler = TemplateCompiler()
    template = '{% summary prompt="Write summary" %}\n'

    result = compiler.compile(template)

    assert result.has_errors is True
    assert result.compiled_template == "{% summary %}\n"
    assert any(item.code == "missing-type" for item in result.diagnostics)
    assert any("summary" in message for message in _messages(result, "error"))

    plain = compiler.compile("{% summary %}\n")
    assert plain.has_errors is False
    assert plain.compiled_template == "{% summary %}\n"


def test_compile_adjacent_yaml_block_overrides_inline_params():
    compiler = TemplateCompiler()
    template = (
        '{% summary type="llm" prompt="inline" %}\n\n'
        "```report-agent\n"
        'prompt: "block"\n'
        'system_prompt: "Polish this"\n'
        "```\n"
    )

    result = compiler.compile(template)

    assert result.has_errors is False
    assert result.compiled_template.strip() == "{% summary %}"
    assert result.compiled_fillings["summary"]["type"] == "llm"
    assert result.compiled_fillings["summary"]["prompt"] == "block"
    assert result.compiled_fillings["summary"]["system_prompt"] == "Polish this"
    assert result.bindings["summary"]["block"] is not None


def test_compile_non_adjacent_block_is_not_bound():
    compiler = TemplateCompiler()
    template = (
        '{% summary type="llm" prompt="inline" %}\n'
        "\n"
        "Intervening text.\n"
        "\n"
        "```report-agent\n"
        'prompt: "block"\n'
        "```\n"
    )

    result = compiler.compile(template)

    assert result.has_errors is False
    assert result.compiled_fillings["summary"]["prompt"] == "inline"
    assert "```report-agent" in result.compiled_template


def test_compile_rejects_duplicate_placeholder_names():
    compiler = TemplateCompiler()
    template = (
        '{% summary type="llm" prompt="one" %}\n\n'
        "{% summary %}\n"
    )

    result = compiler.compile(template)

    assert result.has_errors is True
    assert any("summary" in message for message in _messages(result, "error"))
    assert any("重复" in message for message in _messages(result, "error"))


def test_compile_reports_invalid_yaml_unknown_type_and_missing_field():
    compiler = TemplateCompiler()

    invalid_yaml = compiler.compile(
        "{% summary %}\n\n```report-agent\nprompt: [broken\n```\n"
    )
    assert invalid_yaml.has_errors is True
    assert any("YAML" in message for message in _messages(invalid_yaml, "error"))

    unknown_type = compiler.compile('{% chart type="weather" city="北京" %}\n')
    assert unknown_type.has_errors is True
    assert any("weather" in message for message in _messages(unknown_type, "error"))

    missing_field = compiler.compile('{% context type="rag" dataset_id="industry" %}\n')
    assert missing_field.has_errors is True
    assert any("query" in message for message in _messages(missing_field, "error"))


def test_compile_warns_on_unused_fields_and_explicit_override():
    compiler = TemplateCompiler()
    template = '{% summary type="llm" prompt="draft" extra="unused" %}\n'

    result = compiler.compile(
        template,
        explicit_fillings={"summary": {"type": "llm", "prompt": "override"}},
    )

    assert result.has_errors is False
    warnings = _messages(result, "warning")
    assert any("extra" in message for message in warnings)
    assert any("override" in message for message in warnings)

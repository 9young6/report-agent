"""Compile Markdown authoring syntax into template + fillings."""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
import hashlib
import json
import re
from typing import Any

import yaml

from report_agent.core.patterns import find_placeholders, param_re, placeholder_re
from report_agent.exceptions import ReportGenerationError


def _schema_from_registry(author_type: str) -> dict[str, Any] | None:
    """Build validation schema from FillerRegistry for dynamic filler types."""
    try:
        from report_agent.fillers.registry import FillerRegistry
        schema = FillerRegistry.get_schema(author_type)
    except (ValueError, ImportError):
        return None

    fields = schema.get("fields", [])
    defaults: dict[str, Any] = {"type": author_type}
    allowed: set[str] = {"type"}
    required: set[str] = set()
    int_fields: set[str] = set()

    for f in fields:
        fname = f["name"]
        allowed.add(fname)
        if f.get("default") is not None:
            defaults[fname] = f["default"]
        if f.get("required"):
            required.add(fname)
        if f["type"] == "number":
            int_fields.add(fname)

    return {
        "defaults": defaults,
        "required": required,
        "allowed": allowed,
        "int_fields": int_fields,
    }


@dataclass(frozen=True)
class TemplateDiagnostic:
    level: str
    code: str
    message: str
    name: str | None = None
    location: dict[str, int] | None = None

    def to_dict(self) -> dict[str, Any]:
        data = {
            "level": self.level,
            "code": self.code,
            "message": self.message,
        }
        if self.name is not None:
            data["name"] = self.name
        if self.location is not None:
            data["location"] = self.location
        return data


@dataclass(frozen=True)
class CompileResult:
    compiled_template: str
    compiled_fillings: dict[str, dict[str, Any]]
    bindings: dict[str, dict[str, Any]]
    diagnostics: list[TemplateDiagnostic]
    has_authoring_syntax: bool

    @property
    def has_errors(self) -> bool:
        return any(item.level == "error" for item in self.diagnostics)

    def to_dict(self) -> dict[str, Any]:
        return {
            "compiled_template": self.compiled_template,
            "compiled_fillings": self.compiled_fillings,
            "bindings": self.bindings,
            "diagnostics": [item.to_dict() for item in self.diagnostics],
        }


@dataclass(frozen=True)
class _PlaceholderMatch:
    name: str
    params: dict[str, str]
    raw: str
    start: int
    end: int
    location: dict[str, int]


@dataclass(frozen=True)
class _BlockMatch:
    body: str
    start: int
    end: int
    start_location: dict[str, int]
    end_location: dict[str, int]


class TemplateCompiler:
    """Compile authoring placeholders into legacy template + fillings form."""

    _placeholder_re = placeholder_re
    _param_re = param_re
    _block_re = re.compile(
        r"```report-agent[ \t]*\r?\n(?P<body>.*?)(?:\r?\n)```[ \t]*(?:\r?\n)?",
        re.DOTALL,
    )

    def __init__(self) -> None:
        self._cache: OrderedDict[str, CompileResult] = OrderedDict()
        self._max_cache_size = 128

    @staticmethod
    def _cache_key(template_text: str, explicit_fillings: dict[str, dict[str, Any]] | None) -> str:
        data = json.dumps({"text": template_text, "fillings": explicit_fillings}, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(data.encode("utf-8")).hexdigest()

    def compile(
        self,
        template_text: str,
        explicit_fillings: dict[str, dict[str, Any]] | None = None,
    ) -> CompileResult:
        key = self._cache_key(template_text, explicit_fillings)
        if key in self._cache:
            return self._cache[key]

        placeholders = self._scan_placeholders(template_text)
        blocks = self._scan_blocks(template_text)
        diagnostics: list[TemplateDiagnostic] = []
        bindings: dict[str, dict[str, Any]] = {}
        compiled_fillings: dict[str, dict[str, Any]] = {}
        replacements: list[tuple[int, int, str]] = []
        consumed_blocks: set[int] = set()
        has_authoring_syntax = False

        for placeholder in placeholders:
            block = self._find_adjacent_block(
                template_text,
                placeholder,
                blocks,
                consumed_blocks,
            )
            is_authoring = bool(placeholder.params) or block is not None
            if not is_authoring:
                continue

            has_authoring_syntax = True
            if block is not None:
                consumed_blocks.add(block.start)

            bindings[placeholder.name] = {
                "placeholder": placeholder.location,
                "block": block.start_location if block is not None else None,
            }
            replacements.append(
                (placeholder.start, placeholder.end, f"{{% {placeholder.name} %}}")
            )
            if block is not None:
                replacements.append((block.start, block.end, ""))

            config, item_diagnostics = self._compile_placeholder(placeholder, block)
            diagnostics.extend(item_diagnostics)
            if config is not None and placeholder.name not in compiled_fillings:
                bindings[placeholder.name]["type"] = config.get("type")
                compiled_fillings[placeholder.name] = config

        if has_authoring_syntax:
            duplicates = self._find_duplicate_names(placeholders)
            for name, items in duplicates.items():
                first = items[0]
                diagnostics.append(
                    TemplateDiagnostic(
                        level="error",
                        code="duplicate-placeholder-name",
                        message=f"占位符 '{name}' 重复定义，作者语法要求逻辑名唯一。",
                        name=name,
                        location=first.location,
                    )
                )

        if explicit_fillings:
            for name in sorted(set(explicit_fillings) & set(compiled_fillings)):
                diagnostics.append(
                    TemplateDiagnostic(
                        level="warning",
                        code="explicit-filling-override",
                        message=(
                            f"placeholder '{name}' has a compiled authoring config, "
                            "but an explicit fillings override is also present."
                        ),
                        name=name,
                        location=bindings.get(name, {}).get("placeholder"),
                    )
                )

        compiled_template = self._apply_replacements(template_text, replacements)
        result = CompileResult(
            compiled_template=compiled_template,
            compiled_fillings=compiled_fillings,
            bindings=bindings,
            diagnostics=diagnostics,
            has_authoring_syntax=has_authoring_syntax,
        )
        self._cache[key] = result
        if len(self._cache) > self._max_cache_size:
            self._cache.popitem(last=False)
        return result

    def compile_or_raise(
        self,
        template_text: str,
        explicit_fillings: dict[str, dict[str, Any]] | None = None,
    ) -> CompileResult:
        result = self.compile(template_text, explicit_fillings=explicit_fillings)
        if result.has_errors:
            raise ReportGenerationError(self.format_diagnostics(result.diagnostics))
        return result

    @staticmethod
    def format_diagnostics(diagnostics: list[TemplateDiagnostic]) -> str:
        errors = [item for item in diagnostics if item.level == "error"]
        if not errors:
            return ""

        lines = ["模板编译失败:"]
        for item in errors:
            location = ""
            if item.location is not None:
                location = f" (line {item.location['line']}, column {item.location['column']})"
            lines.append(f"- {item.message}{location}")
        return "\n".join(lines)

    def _scan_placeholders(self, text: str) -> list[_PlaceholderMatch]:
        items: list[_PlaceholderMatch] = []
        for match in find_placeholders(text):
            inner = match.inner
            params = self._extract_params(inner)
            node_spec = self._param_re.sub("", inner)
            parts = node_spec.strip().split()
            if not parts:
                continue
            items.append(
                _PlaceholderMatch(
                    name=parts[0],
                    params=params,
                    raw=match.raw,
                    start=match.start,
                    end=match.end,
                    location=self._span_to_location(text, match.start, match.end),
                )
            )
        return items

    def _scan_blocks(self, text: str) -> list[_BlockMatch]:
        items: list[_BlockMatch] = []
        for match in self._block_re.finditer(text):
            items.append(
                _BlockMatch(
                    body=match.group("body"),
                    start=match.start(),
                    end=match.end(),
                    start_location=self._span_to_location(text, match.start(), match.start()),
                    end_location=self._span_to_location(text, match.end(), match.end()),
                )
            )
        return items

    @staticmethod
    def _extract_params(inner: str) -> dict[str, str]:
        params: dict[str, str] = {}
        for param_match in TemplateCompiler._param_re.finditer(inner):
            params[param_match.group(1)] = param_match.group(3)
        return params

    def _find_adjacent_block(
        self,
        text: str,
        placeholder: _PlaceholderMatch,
        blocks: list[_BlockMatch],
        consumed_blocks: set[int],
    ) -> _BlockMatch | None:
        for block in blocks:
            if block.start in consumed_blocks or block.start < placeholder.end:
                continue
            between = text[placeholder.end:block.start]
            if between.strip():
                return None
            return block
        return None

    def _compile_placeholder(
        self,
        placeholder: _PlaceholderMatch,
        block: _BlockMatch | None,
    ) -> tuple[dict[str, Any] | None, list[TemplateDiagnostic]]:
        diagnostics: list[TemplateDiagnostic] = []
        inline = dict(placeholder.params)
        block_config: dict[str, Any] = {}

        if block is not None:
            try:
                parsed = yaml.safe_load(block.body) if block.body.strip() else {}
            except yaml.YAMLError as exc:
                diagnostics.append(
                    TemplateDiagnostic(
                        level="error",
                        code="invalid-yaml",
                        message=f"placeholder '{placeholder.name}' 的 report-agent YAML 无法解析: {exc}",
                        name=placeholder.name,
                        location=block.start_location,
                    )
                )
                return None, diagnostics
            if parsed is None:
                parsed = {}
            if not isinstance(parsed, dict):
                diagnostics.append(
                    TemplateDiagnostic(
                        level="error",
                        code="invalid-block-shape",
                        message=f"placeholder '{placeholder.name}' 的 report-agent 块必须是 YAML 对象。",
                        name=placeholder.name,
                        location=block.start_location,
                    )
                )
                return None, diagnostics
            block_config = parsed

        author_type = block_config.get("type", inline.get("type"))
        if not author_type:
            diagnostics.append(
                TemplateDiagnostic(
                    level="error",
                    code="missing-type",
                    message=f"placeholder '{placeholder.name}' 缺少 type，作者语法一期仅支持 llm/rag。",
                    name=placeholder.name,
                    location=placeholder.location,
                )
            )
            return None, diagnostics

        schema = _schema_from_registry(author_type)
        if schema is None:
            diagnostics.append(
                TemplateDiagnostic(
                    level="error",
                    code="unsupported-type",
                    message=f"placeholder '{placeholder.name}' 使用了不受支持的作者类型 '{author_type}'。",
                    name=placeholder.name,
                    location=placeholder.location,
                )
            )
            return None, diagnostics
        config = dict(schema["defaults"])
        config.update(inline)
        config.update(block_config)
        config["type"] = author_type

        for key in schema["int_fields"]:
            if key in config and config[key] not in (None, ""):
                try:
                    config[key] = int(config[key])
                except (TypeError, ValueError):
                    diagnostics.append(
                        TemplateDiagnostic(
                            level="error",
                            code="invalid-number",
                            message=f"placeholder '{placeholder.name}' 的字段 '{key}' 必须是整数。",
                            name=placeholder.name,
                            location=placeholder.location,
                        )
                    )
                    return None, diagnostics

        for field in sorted(schema["required"]):
            if self._is_blank(config.get(field)):
                diagnostics.append(
                    TemplateDiagnostic(
                        level="error",
                        code="missing-required-field",
                        message=f"placeholder '{placeholder.name}' 缺少必填字段 '{field}'。",
                        name=placeholder.name,
                        location=placeholder.location,
                    )
                )

        for field in sorted(set(config) - set(schema["allowed"])):
            diagnostics.append(
                TemplateDiagnostic(
                    level="warning",
                    code="unused-field",
                    message=f"placeholder '{placeholder.name}' 包含未使用字段 '{field}'。",
                    name=placeholder.name,
                    location=placeholder.location,
                )
            )

        if any(item.level == "error" for item in diagnostics):
            return None, diagnostics
        return config, diagnostics

    @staticmethod
    def _apply_replacements(text: str, replacements: list[tuple[int, int, str]]) -> str:
        if not replacements:
            return text

        result_parts: list[str] = []
        cursor = 0
        for start, end, replacement in sorted(replacements, key=lambda item: item[0]):
            if start < cursor:
                continue
            result_parts.append(text[cursor:start])
            result_parts.append(replacement)
            cursor = end
        result_parts.append(text[cursor:])
        return "".join(result_parts)

    @staticmethod
    def _find_duplicate_names(
        placeholders: list[_PlaceholderMatch],
    ) -> dict[str, list[_PlaceholderMatch]]:
        groups: dict[str, list[_PlaceholderMatch]] = {}
        for item in placeholders:
            groups.setdefault(item.name, []).append(item)
        return {name: items for name, items in groups.items() if len(items) > 1}

    @staticmethod
    def _is_blank(value: Any) -> bool:
        return value is None or (isinstance(value, str) and value.strip() == "")

    @staticmethod
    def _span_to_location(text: str, start: int, end: int) -> dict[str, int]:
        line = text.count("\n", 0, start) + 1
        line_start = text.rfind("\n", 0, start)
        if line_start == -1:
            line_start = -1
        end_line = text.count("\n", 0, end) + 1
        end_line_start = text.rfind("\n", 0, end)
        if end_line_start == -1:
            end_line_start = -1
        return {
            "line": line,
            "column": start - line_start,
            "offset": start,
            "end_line": end_line,
            "end_column": end - end_line_start,
            "end_offset": end,
        }

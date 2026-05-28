"""Core report generator: parse template, fill placeholders, export DOCX."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Optional

import yaml

from report_agent.core.exporter import MarkdownExporter
from report_agent.core.parser import TemplateParser
from report_agent.core.template_compiler import TemplateCompiler
from report_agent.exceptions import ReportGenerationError
from report_agent.fillers.result import FillerResult

# Trigger built-in filler registration on import
from report_agent import fillers  # noqa: F401
from report_agent.fillers.registry import FillerRegistry


class ReportGenerator:
    """Generate reports from Markdown templates with configurable fillings."""

    def __init__(
        self,
        ragflow_endpoint: str = "http://localhost:9380",
        ragflow_api_key: str = "",
        ragflow_api_path: str = "/api/retrieval",
        llm_endpoint: str = "http://localhost:8000/v1",
        llm_api_key: str = "sk-no-key",
        llm_model: Optional[str] = None,
        image_endpoint: Optional[str] = None,
        mock_mode: bool = False,
        dry_run: bool = False,
        font_name: str = "SimSun",
    ) -> None:
        self.ragflow_endpoint = ragflow_endpoint
        self.ragflow_api_key = ragflow_api_key
        self.ragflow_api_path = ragflow_api_path
        self.llm_endpoint = llm_endpoint
        self.llm_api_key = llm_api_key
        self.llm_model = llm_model
        self.image_endpoint = image_endpoint
        self.mock_mode = mock_mode
        self.dry_run = dry_run
        self.font_name = font_name
        self._results: dict[str, FillerResult] = {}
        self._filler_instances: dict[str, Any] = {}

    @classmethod
    def from_config(cls, config_path: str | Path) -> ReportGenerator:
        """Load generator settings from a YAML config file."""
        with open(config_path, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f)

        return cls(
            ragflow_endpoint=cfg.get("ragflow_endpoint", "http://localhost:9380"),
            ragflow_api_key=cfg.get("ragflow_api_key", ""),
            ragflow_api_path=cfg.get("ragflow_api_path", "/api/retrieval"),
            llm_endpoint=cfg.get("llm_endpoint", "http://localhost:8000/v1"),
            llm_api_key=cfg.get("llm_api_key", "sk-no-key"),
            llm_model=cfg.get("llm_model"),
            image_endpoint=cfg.get("image_endpoint"),
            mock_mode=cfg.get("mock_mode", False),
            dry_run=cfg.get("dry_run", False),
            font_name=cfg.get("font_name", "SimSun"),
        )

    async def generate(
        self,
        template: str | Path,
        output: str | Path,
        fillings: Optional[dict[str, dict[str, Any]]] = None,
        config_path: Optional[str | Path] = None,
    ) -> str:
        """Generate a report.

        Args:
            template: Markdown template string or path.
            output: Output DOCX path.
            fillings: Mapping from placeholder name to filling config.
            config_path: Optional YAML config path. If provided, fillings are
                         read from config['fillings'] and merged with fillings arg.

        Returns:
            Rendered Markdown text.

        Raises:
            ReportGenerationError: On configuration mismatch or runtime failure.
        """
        # Load template
        if isinstance(template, Path) or (
            isinstance(template, str) and Path(template).exists()
        ):
            template_path = Path(template)
            template_text = template_path.read_text(encoding="utf-8")
        else:
            template_text = str(template)
        self._template_text = template_text

        config_fillings: dict[str, dict[str, Any]] = {}
        if config_path is not None:
            cfg = yaml.safe_load(Path(config_path).read_text(encoding="utf-8"))
            config_fillings.update(cfg.get("fillings", {}))

        merged_explicit: dict[str, dict[str, Any]] = {
            name: dict(cfg) for name, cfg in config_fillings.items()
        }
        if fillings is not None:
            merged_explicit.update(fillings)

        compiler = TemplateCompiler()
        compiled = compiler.compile_or_raise(
            template_text,
            explicit_fillings=merged_explicit,
        )
        for item in compiled.diagnostics:
            if item.level == "warning":
                logging.getLogger("report_agent.generator").warning(item.message)

        parser = TemplateParser(compiled.compiled_template)
        placeholders = parser.parse()
        placeholder_names = {p.node_id for p in placeholders}

        # Load fillings
        all_fillings: dict[str, dict[str, Any]] = {
            name: dict(cfg) for name, cfg in compiled.compiled_fillings.items()
        }
        all_fillings.update(config_fillings)
        if fillings is not None:
            all_fillings.update(fillings)

        # Cross-validation
        missing = placeholder_names - set(all_fillings.keys())
        if missing:
            available = FillerRegistry.list()
            raise ReportGenerationError(
                f"模板中的以下占位符缺少配置: {', '.join(sorted(missing))}\n"
                f"请在 fillings 中添加这些占位符的配置。"
                f"当前已注册的填充类型: {available}"
            )
        extra = set(all_fillings.keys()) - placeholder_names
        if extra:
            logging.getLogger("report_agent.generator").warning(
                f"配置中多余的占位符（模板中未使用）: {', '.join(sorted(extra))}"
            )

        # Fill each placeholder
        self._results = {}
        self._filler_instances = {}
        for ph in placeholders:
            name = ph.node_id
            cfg = dict(all_fillings[name])
            # Merge inline template params as overrides
            cfg.update(ph.params)
            # Inject template context for context-aware generation
            if ph.context_before or ph.context_after:
                cfg["_context"] = {
                    "before": ph.context_before,
                    "after": ph.context_after,
                }
            try:
                raw_result = await self._fill(name, cfg)
            except ReportGenerationError:
                raise
            except Exception as exc:
                raise ReportGenerationError(
                    f"填充占位符 '{name}' 失败: {exc}\n"
                    f"配置: {cfg}"
                ) from exc
            if isinstance(raw_result, FillerResult):
                self._results[name] = raw_result
            else:
                self._results[name] = FillerResult(
                    value=raw_result,
                    mime_type="text/markdown",
                    meta={},
                )
            if self.dry_run:
                logging.getLogger("report_agent.generator").info(
                    f"[dry_run] '{name}' => {str(self._results[name])[:200]}"
                )

        # Render
        rendered = parser.render(
            {k: {"result": str(v)} for k, v in self._results.items()}
        )

        if self.dry_run:
            logging.getLogger("report_agent.generator").info(
                "[dry_run] 渲染完成，未写入 DOCX（dry_run=true）"
            )
            return rendered

        # Export
        exporter = MarkdownExporter(font_name=self.font_name)
        exporter.export(rendered, str(output), title=Path(output).stem)
        return rendered

    async def _fill(self, name: str, cfg: dict[str, Any]) -> str:
        """Fill a single placeholder using the registered filler."""
        ftype = cfg.get("type")
        if not ftype:
            available = FillerRegistry.list()
            raise ReportGenerationError(
                f"占位符 '{name}' 尚未配置 filler type。"
                f" 当前可用类型: {available}"
            )

        if ftype not in self._filler_instances:
            self._filler_instances[ftype] = FillerRegistry.create(ftype, self)

        return await self._filler_instances[ftype].fill(name, cfg)

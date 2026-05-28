"""Batch report generation with parameter matrix."""
from __future__ import annotations

import itertools
from pathlib import Path
from typing import Any

from jinja2 import meta
from jinja2.sandbox import SandboxedEnvironment
import yaml

from report_agent.core.security import validate_output_path
from report_agent.exceptions import ReportGenerationError
from report_agent.generator import ReportGenerator


class BatchGenerator:
    """Generate multiple reports by iterating over a parameter matrix."""

    def __init__(self, generator: ReportGenerator) -> None:
        self.generator = generator
        self._render_env = SandboxedEnvironment()
        # Use non-conflicting block delimiters so `{% placeholder %}` stays intact.
        self._template_env = SandboxedEnvironment(
            block_start_string="[%", block_end_string="%]"
        )

    async def run(
        self,
        template: str | Path,
        fillings: dict[str, dict[str, Any]],
        params: dict[str, list[Any]],
        output_pattern: str,
        output_dir: str | Path | None = None,
    ) -> list[Path]:
        """Run batch generation."""
        if not params:
            raise ReportGenerationError("参数矩阵为空，没有可生成的组合。")
        for key, values in params.items():
            if not values:
                raise ReportGenerationError(f"参数 '{key}' 的取值列表为空。")

        template_text = self._load_template(template)
        self._validate_template_variables(template_text, fillings, output_pattern, params)

        keys = list(params.keys())
        value_lists = [params[key] for key in keys]
        outputs: list[Path] = []

        for combo in itertools.product(*value_lists):
            ctx = dict(zip(keys, combo))
            rendered_template = self._template_env.from_string(template_text).render(ctx)
            rendered_fillings = self._render_dict(fillings, ctx)
            rendered_output = self._render_env.from_string(output_pattern).render(ctx)
            out_path = (
                Path(output_dir) / rendered_output if output_dir else Path(rendered_output)
            )
            validate_output_path(out_path)
            out_path.parent.mkdir(parents=True, exist_ok=True)

            await self.generator.generate(
                template=rendered_template,
                output=out_path,
                fillings=rendered_fillings,
            )
            outputs.append(out_path)

        return outputs

    def _validate_template_variables(
        self,
        template_text: str,
        fillings: dict[str, dict[str, Any]],
        output_pattern: str,
        params: dict[str, list[Any]],
    ) -> None:
        all_vars = set()
        for cfg in fillings.values():
            all_vars.update(self._collect_vars(cfg, self._render_env))

        all_vars.update(meta.find_undeclared_variables(self._render_env.parse(output_pattern)))
        all_vars.update(
            meta.find_undeclared_variables(self._template_env.parse(template_text))
        )

        missing = all_vars - set(params.keys())
        if missing:
            raise ReportGenerationError(
                f"batch 配置缺少参数: {', '.join(sorted(missing))}"
            )

    @classmethod
    def _collect_vars(cls, value: Any, env: SandboxedEnvironment) -> set[str]:
        if isinstance(value, str):
            return set(meta.find_undeclared_variables(env.parse(value)))
        if isinstance(value, dict):
            result: set[str] = set()
            for item in value.values():
                result.update(cls._collect_vars(item, env))
            return result
        if isinstance(value, list):
            result: set[str] = set()
            for item in value:
                result.update(cls._collect_vars(item, env))
            return result
        return set()

    @staticmethod
    def _load_template(template: str | Path) -> str:
        if isinstance(template, Path) or (
            isinstance(template, str) and Path(template).exists()
        ):
            return Path(template).read_text(encoding="utf-8")
        return str(template)

    @staticmethod
    def _render_value(value: Any, ctx: dict[str, Any], env: SandboxedEnvironment | None = None) -> Any:
        """Recursively render Jinja2 strings in a value."""
        if env is None:
            env = SandboxedEnvironment()
        if isinstance(value, str):
            return env.from_string(value).render(ctx)
        if isinstance(value, dict):
            return {k: BatchGenerator._render_value(v, ctx, env) for k, v in value.items()}
        if isinstance(value, list):
            return [BatchGenerator._render_value(item, ctx, env) for item in value]
        return value

    def _render_dict(
        self,
        data: dict[str, dict[str, Any]], ctx: dict[str, Any]
    ) -> dict[str, dict[str, Any]]:
        """Render Jinja2 strings throughout a fillings config dict."""
        result: dict[str, dict[str, Any]] = {}
        for key, cfg in data.items():
            result[key] = {
                inner_key: BatchGenerator._render_value(value, ctx, self._render_env)
                for inner_key, value in cfg.items()
            }
        return result

    @classmethod
    def from_config(
        cls, config_path: str | Path, generator: ReportGenerator | None = None
    ) -> "BatchGenerator":
        """Load batch settings from a YAML config file."""
        with open(config_path, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f)

        batch_cfg = cfg.get("batch")
        if not batch_cfg:
            raise ReportGenerationError("配置文件中缺少 'batch' 部分。")

        gen = generator or ReportGenerator.from_config(config_path)
        instance = cls(gen)
        instance._config = cfg
        instance._batch_cfg = batch_cfg
        return instance

    async def run_from_config(
        self,
        template: str | Path,
        config_path: str | Path | None = None,
        output_dir: str | Path | None = None,
    ) -> list[Path]:
        """Run batch using pre-loaded config (from ``from_config``)."""
        cfg = getattr(self, "_config", None)
        batch_cfg = getattr(self, "_batch_cfg", None)
        if cfg is None or batch_cfg is None:
            raise ReportGenerationError("请先调用 from_config() 加载配置。")

        return await self.run(
            template=template,
            fillings=cfg.get("fillings", {}),
            params=batch_cfg.get("params", {}),
            output_pattern=batch_cfg.get("output_pattern", "output.docx"),
            output_dir=output_dir,
        )

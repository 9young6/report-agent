"""Core report generator: parse template, fill placeholders, export DOCX."""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any, Optional

import yaml

from report_agent.clients.llm_client import LLMClient
from report_agent.clients.ragflow_client import RAGFlowClient
from report_agent.core.calc import safe_eval
from report_agent.core.exporter import MarkdownExporter
from report_agent.core.parser import Placeholder, TemplateParser


class ReportGenerationError(Exception):
    """Raised when report generation fails with a user-friendly message."""

    pass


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
        self.mock_mode = mock_mode
        self.dry_run = dry_run
        self.font_name = font_name
        self._results: dict[str, Any] = {}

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

        # Parse placeholders
        parser = TemplateParser(template_text)
        placeholders = parser.parse()
        placeholder_names = {p.node_id for p in placeholders}

        # Load fillings
        all_fillings: dict[str, dict[str, Any]] = {}
        if config_path is not None:
            cfg = yaml.safe_load(Path(config_path).read_text(encoding="utf-8"))
            all_fillings.update(cfg.get("fillings", {}))
        if fillings is not None:
            all_fillings.update(fillings)

        # Cross-validation
        missing = placeholder_names - set(all_fillings.keys())
        if missing:
            raise ReportGenerationError(
                f"模板中的以下占位符缺少配置: {', '.join(sorted(missing))}\n"
                f"请在 fillings 中添加这些占位符的配置。"
            )
        extra = set(all_fillings.keys()) - placeholder_names
        if extra:
            print(f"[警告] 配置中多余的占位符（模板中未使用）: {', '.join(sorted(extra))}")

        # Fill each placeholder
        self._results = {}
        for ph in placeholders:
            name = ph.node_id
            cfg = all_fillings[name]
            try:
                result = await self._fill(name, cfg)
            except ReportGenerationError:
                raise
            except Exception as exc:
                raise ReportGenerationError(
                    f"填充占位符 '{name}' 失败: {exc}\n"
                    f"配置: {cfg}"
                ) from exc
            self._results[name] = result
            if self.dry_run:
                print(f"[dry_run] '{name}' => {str(result)[:200]}")

        # Render
        rendered = parser.render(
            {k: {"result": v} for k, v in self._results.items()}
        )

        if self.dry_run:
            print(f"[dry_run] 渲染完成，未写入 DOCX（dry_run=true）")
            return rendered

        # Export
        exporter = MarkdownExporter(font_name=self.font_name)
        exporter.export(rendered, str(output), title=Path(output).stem)
        return rendered

    async def _fill(self, name: str, cfg: dict[str, Any]) -> str:
        """Fill a single placeholder."""
        ftype = cfg.get("type", "llm")

        if ftype == "rag":
            result = await self._fill_rag(cfg)
        elif ftype == "calc":
            result = await self._fill_calc(cfg)
        elif ftype == "llm":
            result = await self._fill_llm(cfg)
        else:
            raise ReportGenerationError(
                f"占位符 '{name}' 的 type '{ftype}' 不支持。"
                f"支持的类型: rag, calc, llm"
            )

        # Optional post-processing (e.g., LLM polish/verify)
        post = cfg.get("post_process")
        if post:
            system = post.get("system_prompt", "")
            prompt = f"{system}\n\n{result}" if system else result
            async with LLMClient(
                base_url=self.llm_endpoint,
                api_key=self.llm_api_key,
                model=self.llm_model,
                mock_mode=self.mock_mode,
            ) as client:
                result = await client.chat(prompt, system=system)

        return str(result)

    async def _fill_rag(self, cfg: dict[str, Any]) -> str:
        """Retrieve from RAGFlow."""
        query = cfg.get("query", "")
        dataset_id = cfg.get("dataset_id", "")
        top_k = cfg.get("top_k", 5)

        if self.mock_mode:
            return f"[MOCK RAG] query='{query}' dataset='{dataset_id}'"

        try:
            async with RAGFlowClient(
                base_url=self.ragflow_endpoint,
                api_key=self.ragflow_api_key,
                api_path=self.ragflow_api_path,
            ) as client:
                chunks = await client.retrieve(
                    query=query,
                    dataset_id=dataset_id,
                    top_k=top_k,
                )
        except Exception as exc:
            raise ReportGenerationError(
                f"RAGFlow 检索失败 ({self.ragflow_endpoint}{self.ragflow_api_path}): {exc}\n"
                f"请检查: 1) RAGFlow 服务是否已启动; "
                f"2) API 路径是否正确 (常见路径: /api/retrieval, /api/conversation)"
            ) from exc

        lines = []
        for chunk in chunks:
            score = chunk.get("score", 0.0)
            content = chunk.get("content", "")
            lines.append(f"[相似度 {score:.2f}] {content}")
        return "\n\n".join(lines)

    async def _fill_calc(self, cfg: dict[str, Any]) -> str:
        """Evaluate a calculation expression."""
        source = cfg.get("source", "")
        source_type = cfg.get("source_type", "")
        expression = cfg.get("expression", "")

        if not expression:
            raise ReportGenerationError("calc 类型缺少必填字段 'expression'")

        if self.mock_mode:
            return f"[MOCK CALC] {expression}"

        import pandas as pd
        from sqlalchemy import create_engine

        local_ns: dict[str, Any] = {
            "pd": pd,
            "sum": sum,
            "len": len,
            "max": max,
            "min": min,
            "abs": abs,
            "round": round,
        }

        if source:
            if source_type == "csv" or source.lower().endswith(".csv"):
                df = pd.read_csv(source)
            elif source_type in ("excel", "xlsx") or source.lower().endswith(
                (".xlsx", ".xls")
            ):
                df = pd.read_excel(source)
            elif source_type == "sql":
                connection_string = cfg.get("connection_string", "")
                query = cfg.get("sql_query", "")
                if not connection_string:
                    raise ReportGenerationError(
                        "sql 类型缺少 'connection_string'"
                    )
                engine = create_engine(connection_string)
                df = pd.read_sql(query, engine)
            else:
                df = pd.read_csv(source)
            local_ns["df"] = df

        # Make previous results available
        for key, value in self._results.items():
            local_ns[key] = value

        try:
            result = safe_eval(expression, local_ns)
        except Exception as exc:
            raise ReportGenerationError(
                f"计算表达式执行失败: '{expression}'\n"
                f"可用变量: {list(local_ns.keys())}\n"
                f"错误: {exc}"
            ) from exc

        return str(result)

    async def _fill_llm(self, cfg: dict[str, Any]) -> str:
        """Generate text via LLM."""
        prompt_template = cfg.get("prompt", "")
        system = cfg.get("system_prompt", "")

        if self.mock_mode:
            return f"[MOCK LLM] {prompt_template[:60]}..."

        # Build context from previous results
        context = dict(self._results)
        prompt = prompt_template
        for key, value in context.items():
            prompt = prompt.replace(f"{{{{{key}}}}}", str(value))

        try:
            async with LLMClient(
                base_url=self.llm_endpoint,
                api_key=self.llm_api_key,
                model=self.llm_model,
                mock_mode=self.mock_mode,
            ) as client:
                return await client.chat(prompt, system=system)
        except Exception as exc:
            raise ReportGenerationError(
                f"LLM 调用失败 ({self.llm_endpoint}): {exc}\n"
                f"请检查: 1) vLLM/llama.cpp 服务是否已启动; "
                f"2) 端点地址和模型名称是否正确"
            ) from exc

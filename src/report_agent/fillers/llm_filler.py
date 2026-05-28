"""LLM text generation filler."""
from __future__ import annotations

from jinja2.sandbox import SandboxedEnvironment

from report_agent.clients.llm_client import LLMClient
from report_agent.core.outline import build_llm_context
from report_agent.exceptions import ReportGenerationError
from report_agent.fillers.base import BaseFiller
from report_agent.fillers.registry import register_filler
from report_agent.fillers.schema import FieldSchema


@register_filler("llm")
class LLMFiller(BaseFiller):
    """Generate text via LLM with a prompt template."""

    META = {
        "label": "大语言模型",
        "description": "调用 LLM 生成文本",
        "color": "#A78BFA",
    }

    SCHEMA = [
        FieldSchema(
            name="prompt",
            field_type="text",
            label="提示词",
            required=True,
            placeholder="请输入提示词，可用 {{placeholder_name}} 引用其他占位符",
        ),
        FieldSchema(
            name="system_prompt",
            field_type="text",
            label="系统提示词",
        ),
        FieldSchema(
            name="context_mode",
            field_type="select",
            label="上下文模式",
            default="none",
            options=[
                {"label": "无", "value": "none"},
                {"label": "章节大纲", "value": "outline"},
                {"label": "完整上下文", "value": "full"},
            ],
            description="outline=仅章节标题和文档大纲; full=包含已渲染结果的完整上下文",
        ),
        FieldSchema(
            name="max_prompt_length",
            field_type="number",
            label="最大提示词长度",
            default=10000,
        ),
    ]

    async def fill(self, name: str, config: dict) -> str:
        from report_agent.core.presets import build_contextual_prompt

        prompt_template = config.get("prompt", "")
        system = config.get("system_prompt", "")
        context_mode = config.get("context_mode", "none")
        max_prompt_length = config.get("max_prompt_length", 10000)

        if self.generator.mock_mode:
            return f"[MOCK LLM] {prompt_template[:60]}..."

        # Inject template context into system prompt
        ctx = config.get("_context", {})
        if ctx and system:
            system = build_contextual_prompt(
                system,
                before_context=ctx.get("before", ""),
                after_context=ctx.get("after", ""),
            )

        # Build safe context from prior results
        safe_context = {}
        for k, v in self.generator._results.items():
            safe_context[k] = str(v)

        # Enhance with outline/full context if requested
        if context_mode in ("outline", "full"):
            template_text = getattr(self.generator, "_template_text", "")
            if template_text:
                llm_ctx = build_llm_context(
                    template_text, name, self.generator._results
                )
                safe_context["__section_title__"] = llm_ctx["section_title"]
                safe_context["__document_outline__"] = llm_ctx["document_outline"]
                if context_mode == "full":
                    safe_context["__rendered_results__"] = llm_ctx["rendered_results"]
                # Also inject into system prompt for visibility
                outline_hint = f"\n\n【当前章节】{llm_ctx['section_title']}\n\n【文档大纲】\n{llm_ctx['document_outline']}"
                if context_mode == "full":
                    outline_hint += f"\n\n【已渲染结果摘要】\n{llm_ctx['rendered_results'][:2000]}"
                if system:
                    system = system + outline_hint
                else:
                    system = outline_hint

        env = SandboxedEnvironment()
        template = env.from_string(prompt_template)
        prompt = template.render(**safe_context)

        if len(prompt) > max_prompt_length:
            raise ReportGenerationError(
                f"LLM prompt 长度 {len(prompt)} 超过限制 {max_prompt_length}"
            )

        try:
            async with LLMClient(
                base_url=self.generator.llm_endpoint,
                api_key=self.generator.llm_api_key,
                model=self.generator.llm_model,
                mock_mode=self.generator.mock_mode,
            ) as client:
                return await client.chat(prompt, system=system)
        except Exception as exc:
            raise ReportGenerationError(
                f"LLM 调用失败 ({self.generator.llm_endpoint}): {exc}\n"
                f"请检查: 1) vLLM/llama.cpp 服务是否已启动; "
                f"2) 端点地址和模型名称是否正确"
            ) from exc

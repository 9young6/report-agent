"""LLM text generation filler."""
from __future__ import annotations

from jinja2.sandbox import SandboxedEnvironment

from report_agent.clients.llm_client import LLMClient
from report_agent.exceptions import ReportGenerationError
from report_agent.fillers.base import BaseFiller
from report_agent.fillers.registry import register_filler


@register_filler("llm")
class LLMFiller(BaseFiller):
    """Generate text via LLM with a prompt template."""

    async def fill(self, name: str, config: dict) -> str:
        from report_agent.core.presets import build_contextual_prompt

        prompt_template = config.get("prompt", "")
        system = config.get("system_prompt", "")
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

        env = SandboxedEnvironment()
        template = env.from_string(prompt_template)
        # Only pass string/numeric context to avoid code injection
        safe_context = {
            k: str(v) for k, v in self.generator._results.items()
        }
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

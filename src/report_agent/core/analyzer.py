"""Template analyzer: auto-detect placeholders from raw Markdown via LLM."""
from __future__ import annotations

import json
import logging
import re
from typing import Any, Optional

from report_agent.clients.llm_client import LLMClient
from report_agent.core.presets import get_analyzer_prompts, get_preset_prompt
from report_agent.exceptions import ReportGenerationError


logger = logging.getLogger("report_agent.analyzer")


class TemplateAnalyzer:
    """Analyze a raw Markdown document and suggest placeholders + fillings."""

    def __init__(
        self,
        llm_endpoint: str = "http://localhost:8000/v1",
        llm_api_key: str = "sk-no-key",
        llm_model: Optional[str] = None,
        mock_mode: bool = False,
    ) -> None:
        self.llm_endpoint = llm_endpoint
        self.llm_api_key = llm_api_key
        self.llm_model = llm_model
        self.mock_mode = mock_mode

    async def analyze(self, markdown_text: str) -> dict[str, Any]:
        """Analyze markdown and return template with auto-generated placeholders.

        Returns:
            {
                "template": "markdown with {% placeholders %}",
                "fillings": {
                    "placeholder_name": {
                        "type": "rag|llm|...",
                        "scene": "industry_trend|...",
                        "reason": "...",
                        # additional preset fields
                    }
                }
            }
        """
        if self.mock_mode:
            return self._mock_analyze(markdown_text)

        system_prompt, user_prompt = get_analyzer_prompts(markdown_text)

        try:
            async with LLMClient(
                base_url=self.llm_endpoint,
                api_key=self.llm_api_key,
                model=self.llm_model,
                mock_mode=self.mock_mode,
            ) as client:
                raw_response = await client.chat(user_prompt, system=system_prompt)
        except Exception as exc:
            raise ReportGenerationError(
                f"模板分析失败 (LLM {self.llm_endpoint}): {exc}\n"
                "请检查 LLM 服务是否已启动。"
            ) from exc

        return self._parse_response(raw_response, markdown_text)

    def _mock_analyze(self, markdown_text: str) -> dict[str, Any]:
        """Return a mock analysis for testing without LLM."""
        lines = markdown_text.splitlines()
        result_lines: list[str] = []
        fillings: dict[str, Any] = {}
        placeholder_idx = 0

        for line in lines:
            stripped = line.strip()
            # Simple heuristic: long paragraphs that look like content
            if (
                len(stripped) > 80
                and not stripped.startswith("#")
                and not stripped.startswith("|")
                and not stripped.startswith("-")
                and not stripped.startswith("*")
                and not re.match(r"^\d+\.", stripped)
            ):
                name = f"auto_para_{placeholder_idx}"
                result_lines.append(f"{{% {name} %}}")
                fillings[name] = {
                    "type": "llm",
                    "scene": "default",
                    "reason": "长段落内容，建议由AI生成",
                    "prompt": f"请基于上下文，撰写以下内容：{stripped[:100]}...",
                }
                placeholder_idx += 1
            else:
                result_lines.append(line)

        return {
            "template": "\n".join(result_lines),
            "fillings": fillings,
        }

    def _parse_response(self, raw_response: str, original_markdown: str) -> dict[str, Any]:
        """Parse LLM JSON response and merge with preset prompts."""
        # Extract JSON from markdown code block if present
        text = raw_response.strip()
        if text.startswith("```"):
            # Find the JSON content between code fences
            lines = text.splitlines()
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            text = "\n".join(lines)

        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            logger.warning("LLM response is not valid JSON, attempting fallback: %s", exc)
            # Fallback: return original with no placeholders
            return {
                "template": original_markdown,
                "fillings": {},
            }

        template = data.get("template", original_markdown)
        fillings = data.get("fillings", {})

        # Enrich fillings with preset prompts
        for name, cfg in fillings.items():
            ftype = cfg.get("type", "llm")
            scene = cfg.get("scene", "default")
            preset = get_preset_prompt(ftype, scene)
            if preset and ftype in ("rag", "llm"):
                # For RAG, set post_process system_prompt
                if ftype == "rag":
                    cfg["post_process"] = cfg.get("post_process", {})
                    cfg["post_process"]["system_prompt"] = preset
                # For LLM, set system_prompt directly
                elif ftype == "llm":
                    cfg["system_prompt"] = preset

        return {
            "template": template,
            "fillings": fillings,
        }

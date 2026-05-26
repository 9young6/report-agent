"""Image filler: download from URL or generate via API."""
from __future__ import annotations

import hashlib
import mimetypes
from pathlib import Path
from typing import Optional

import httpx

from report_agent.exceptions import ReportGenerationError
from report_agent.fillers.base import BaseFiller
from report_agent.fillers.registry import register_filler


@register_filler("image")
class ImageFiller(BaseFiller):
    """Download an image from URL or generate it, returning Markdown image syntax."""

    async def fill(self, name: str, config: dict) -> str:
        source = config.get("source", "")  # URL or local path
        prompt = config.get("prompt", "")  # Generation prompt
        output_dir = config.get("output_dir", ".")
        width = config.get("width", "")
        alt = config.get("alt", name)

        if self.generator.mock_mode:
            return f"![{alt}]([MOCK IMAGE])"

        out_dir = Path(output_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        if source:
            return await self._download(source, out_dir, alt, width)

        if prompt:
            return await self._generate(prompt, out_dir, alt, width)

        raise ReportGenerationError(
            "image 类型需要 'source' (URL/路径) 或 'prompt' (生成提示)"
        )

    async def _download(
        self, url: str, out_dir: Path, alt: str, width: str
    ) -> str:
        if url.startswith("file://"):
            raise ReportGenerationError(
                "出于安全考虑，file:// URL 不被支持。请使用 http/https 或本地相对路径。"
            )

        ext = self._guess_ext(url) or ".png"
        filename = f"img_{hashlib.sha256(url.encode()).hexdigest()[:12]}{ext}"
        dest = out_dir / filename

        try:
            async with httpx.AsyncClient(timeout=60) as client:
                resp = await client.get(url)
                resp.raise_for_status()
                dest.write_bytes(resp.content)
        except httpx.HTTPError as exc:
            raise ReportGenerationError(f"下载图片失败: {url}\n{exc}") from exc

        rel = self._make_relative(out_dir, dest)
        return self._md_image(alt, str(rel), width)

    async def _generate(
        self, prompt: str, out_dir: Path, alt: str, width: str
    ) -> str:
        # Try to use an image generation endpoint if configured.
        # For now, fall back to placeholder — users can extend this.
        endpoint = getattr(self.generator, "image_endpoint", None)
        if not endpoint:
            raise ReportGenerationError(
                "image 生成需要配置 'image_endpoint'（如 Stable Diffusion API）"
            )

        # Standard OpenAI-compatible image generation
        try:
            async with httpx.AsyncClient(timeout=120) as client:
                resp = await client.post(
                    f"{endpoint}/images/generations",
                    headers={
                        "Authorization": f"Bearer {self.generator.llm_api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "prompt": prompt,
                        "n": 1,
                        "size": "1024x1024",
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                image_url = data["data"][0]["url"]
                return await self._download(image_url, out_dir, alt, width)
        except httpx.HTTPError as exc:
            raise ReportGenerationError(f"图片生成 API 调用失败: {exc}") from exc

    @staticmethod
    def _guess_ext(url: str) -> Optional[str]:
        ctype, _ = mimetypes.guess_type(url)
        if ctype:
            mapping = {
                "image/png": ".png",
                "image/jpeg": ".jpg",
                "image/gif": ".gif",
                "image/webp": ".webp",
            }
            return mapping.get(ctype)
        return None

    @staticmethod
    def _make_relative(base_dir: Path, target: Path) -> Path:
        try:
            return target.relative_to(base_dir)
        except ValueError:
            return target

    @staticmethod
    def _md_image(alt: str, path: str, width: str) -> str:
        if width:
            return f'<img src="{path}" alt="{alt}" width="{width}">'
        return f"![{alt}]({path})"

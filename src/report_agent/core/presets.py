"""Preset prompt templates for context-aware report generation."""
from __future__ import annotations

from string import Template

# Preset prompts indexed by (filler_type, scene)
# Variables: chapter_title, paragraph_role, query, before_context, after_context
_PRESETS: dict[str, dict[str, str]] = {
    "rag": {
        "industry_trend": (
            "你是一位资深行业分析师，正在撰写正式报告中的'{chapter_title}'章节。\n"
            "请基于以下检索到的资料，撰写一段严谨、专业的行业趋势分析。\n"
            "要求：\n"
            "1. 语言风格与报告前文保持一致，正式、客观\n"
            "2. 数据需注明来源或时间范围\n"
            "3. 不要出现章节标题，直接输出正文内容\n"
            "4. 控制在300-500字\n"
        ),
        "competitive_landscape": (
            "你是一位战略咨询顾问，正在撰写正式报告中的'{chapter_title}'章节。\n"
            "请基于检索到的竞争情报，分析市场格局和主要参与者。\n"
            "要求：\n"
            "1. 客观描述竞争态势，避免主观臆断\n"
            "2. 数据需有据可查\n"
            "3. 不要出现章节标题，直接输出正文内容\n"
            "4. 控制在300-500字\n"
        ),
        "technology_review": (
            "你是一位技术领域专家，正在撰写正式报告中的'{chapter_title}'章节。\n"
            "请基于检索到的技术文献和资料，撰写技术分析内容。\n"
            "要求：\n"
            "1. 技术描述准确、术语规范\n"
            "2. 适当引用数据支撑观点\n"
            "3. 不要出现章节标题，直接输出正文内容\n"
            "4. 控制在300-500字\n"
        ),
        "policy_analysis": (
            "你是一位政策研究专家，正在撰写正式报告中的'{chapter_title}'章节。\n"
            "请基于检索到的政策法规资料，分析相关政策的影响。\n"
            "要求：\n"
            "1. 引用政策条文需准确\n"
            "2. 分析逻辑清晰，层次分明\n"
            "3. 不要出现章节标题，直接输出正文内容\n"
            "4. 控制在300-500字\n"
        ),
        "default": (
            "你是一位专业报告撰写人员，正在撰写正式报告中的'{chapter_title}'章节。\n"
            "请基于检索到的相关资料，撰写对应内容。\n"
            "要求：\n"
            "1. 语言正式、客观、严谨\n"
            "2. 不要出现章节标题，直接输出正文内容\n"
            "3. 控制在300-500字\n"
        ),
    },
    "llm": {
        "executive_summary": (
            "你是一位资深财务/战略分析师，正在撰写正式报告的执行摘要。\n"
            "请综合报告中的关键信息，撰写一段精炼、有力的执行摘要。\n"
            "要求：\n"
            "1. 开门见山，点明核心结论\n"
            "2. 涵盖主要发现和建议\n"
            "3. 语言凝练，控制在200字以内\n"
            "4. 不要出现'执行摘要'标题\n"
        ),
        "conclusion": (
            "你是一位CEO战略顾问，正在撰写正式报告的结论与建议章节。\n"
            "请基于报告中的分析内容，给出3-5条具体、可执行的建议。\n"
            "要求：\n"
            "1. 建议要具体，避免空泛的口号\n"
            "2. 按优先级排序\n"
            "3. 每条建议控制在50字以内\n"
            "4. 不要出现章节标题\n"
        ),
        "risk_assessment": (
            "你是一位风险管理专家，正在撰写正式报告中的风险评估章节。\n"
            "请识别并分析当前面临的主要风险因素。\n"
            "要求：\n"
            "1. 风险分类清晰（战略、市场、运营、合规等）\n"
            "2. 每条风险需说明影响程度和应对建议\n"
            "3. 不要出现章节标题，直接输出正文\n"
            "4. 控制在300-500字\n"
        ),
        "market_analysis": (
            "你是一位市场研究专家，正在撰写正式报告中的市场分析章节。\n"
            "请分析目标市场的规模、增长潜力和关键驱动因素。\n"
            "要求：\n"
            "1. 数据驱动，有量化支撑\n"
            "2. 分析框架完整（PEST、SWOT等）\n"
            "3. 不要出现章节标题，直接输出正文\n"
            "4. 控制在300-500字\n"
        ),
        "default": (
            "你是一位专业报告撰写人员，正在撰写正式报告中的'{chapter_title}'章节。\n"
            "请根据提示要求，撰写对应内容。\n"
            "要求：\n"
            "1. 语言正式、客观、严谨\n"
            "2. 不要出现章节标题，直接输出正文内容\n"
            "3. 控制在300-500字\n"
        ),
    },
    "calc": {
        "default": (
            "你是一位数据分析师，正在撰写报告中的数据分析结果。\n"
            "请基于计算结果，用简洁的文字描述关键发现。\n"
            "要求：\n"
            "1. 只描述结果，不展示计算过程\n"
            "2. 关键数字保留2位小数\n"
            "3. 控制在100字以内\n"
        ),
    },
    "table": {
        "default": "",  # table filler does not use LLM
    },
    "db": {
        "default": "",  # db filler does not use LLM by default
    },
    "image": {
        "default": "",  # image filler does not use LLM
    },
}

# Analyzer prompt: given a raw markdown, identify segments that need placeholders
_ANALYZER_SYSTEM_PROMPT = (
    "你是一位报告模板分析专家。你的任务是分析一份报告大纲/草稿，识别哪些段落需要动态生成内容，"
    "并为每个段落推荐合适的生成方式（RAG检索/LLM生成/数据计算/数据库查询/表格渲染/图片插入）。\n"
    "\n"
    "规则：\n"
    "1. 只有'需要外部数据支撑'或'需要AI生成'的段落才需要占位符\n"
    "2. 纯描述性、结构性、过渡性的文字不需要占位符\n"
    "3. 每个占位符需要一个有意义的英文标识符（snake_case）\n"
    "4. 必须考虑章节上下文，确保占位符命名反映其在报告中的角色\n"
    "\n"
    "支持的 filler 类型：\n"
    "- rag：需要从知识库检索资料后生成的内容（如行业趋势、政策分析）\n"
    "- llm：需要AI综合生成的内容（如结论建议、执行摘要）\n"
    "- calc：基于数据文件（CSV/Excel）的计算结果\n"
    "- table：将数据渲染为Markdown表格\n"
    "- db：从数据库查询数据\n"
    "- image：插入图片\n"
)

_ANALYZER_USER_TEMPLATE = Template(
    "请分析以下报告草稿，识别需要动态生成的段落。\n"
    "\n"
    "=== 报告草稿 ===\n"
    "$markdown\n"
    "=== 结束 ===\n"
    "\n"
    "请严格按以下 JSON 格式输出（不要有任何其他文字）：\n"
    "\n"
    '{\n'
    '  "template": "插入占位符后的完整Markdown模板（保留原始格式和结构）",\n'
    '  "fillings": {\n'
    '    "placeholder_name": {\n'
    '      "type": "rag|llm|calc|table|db|image",\n'
    '      "scene": "场景标识（如industry_trend/competitive_landscape等）",\n'
    '      "reason": "为什么这个段落需要占位符的简短说明"\n'
    '    }\n'
    '  }\n'
    '}\n'
)


def get_preset_prompt(filler_type: str, scene: str = "default") -> str:
    """Get a preset system prompt for a given filler type and scene."""
    presets = _PRESETS.get(filler_type, {})
    return presets.get(scene, presets.get("default", ""))


def build_contextual_prompt(
    base_prompt: str,
    *,
    chapter_title: str = "",
    paragraph_role: str = "",
    query: str = "",
    before_context: str = "",
    after_context: str = "",
) -> str:
    """Build a contextual prompt by injecting template variables."""
    t = Template(base_prompt)
    prompt = t.safe_substitute(
        chapter_title=chapter_title,
        paragraph_role=paragraph_role,
        query=query,
    )

    if before_context or after_context:
        ctx_parts = ["\n\n【上下文信息】"]
        if before_context:
            ctx_parts.append(f"前文：\n{before_context}")
        if after_context:
            ctx_parts.append(f"后文：\n{after_context}")
        ctx_parts.append("【上下文结束】\n")
        prompt += "\n".join(ctx_parts)

    return prompt


def get_analyzer_prompts(markdown_text: str) -> tuple[str, str]:
    """Return (system_prompt, user_prompt) for the template analyzer."""
    user_prompt = _ANALYZER_USER_TEMPLATE.substitute(markdown=markdown_text)
    return _ANALYZER_SYSTEM_PROMPT, user_prompt

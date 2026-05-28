#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate a formal Chinese proposal document for the Report Agent project."""

from docx import Document
from docx.shared import Pt, Inches, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


def set_chinese_font(run, font_name="宋体", size=Pt(12), bold=False):
    """Set Chinese font properties for a run."""
    font = run.font
    font.name = font_name
    font.size = size
    font.bold = bold
    font.color.rgb = RGBColor(0x00, 0x00, 0x00)
    r = run._element
    rPr = r.get_or_add_rPr()
    rFonts = OxmlElement('w:rFonts')
    rFonts.set(qn('w:eastAsia'), font_name)
    rPr.insert(0, rFonts)


def set_paragraph_format(para, alignment=WD_ALIGN_PARAGRAPH.JUSTIFY, first_line_indent=Cm(0.74),
                          line_spacing=Pt(22), space_before=Pt(0), space_after=Pt(0)):
    """Set paragraph formatting with Chinese document standards."""
    para.alignment = alignment
    pf = para.paragraph_format
    pf.first_line_indent = first_line_indent
    pf.line_spacing = line_spacing
    pf.space_before = space_before
    pf.space_after = space_after


def add_heading_custom(doc, text, level=1):
    """Add a heading with Chinese formatting: 三号 bold for level 1, 小三 for level 2."""
    if level == 1:
        size = Pt(16)
        font_name = "黑体"
    elif level == 2:
        size = Pt(15)
        font_name = "黑体"
    else:
        size = Pt(14)
        font_name = "黑体"

    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = para.paragraph_format
    pf.line_spacing = Pt(22)
    pf.space_before = Pt(12)
    pf.space_after = Pt(6)
    pf.first_line_indent = Cm(0)

    run = para.add_run(text)
    set_chinese_font(run, font_name=font_name, size=size, bold=True)
    return para


def add_body_paragraph(doc, text, bold=False, alignment=WD_ALIGN_PARAGRAPH.JUSTIFY, first_line_indent=Cm(0.74)):
    """Add a body paragraph with Songti font and 22pt fixed line spacing."""
    para = doc.add_paragraph()
    para.alignment = alignment
    pf = para.paragraph_format
    pf.first_line_indent = first_line_indent
    pf.line_spacing = Pt(22)
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)

    run = para.add_run(text)
    set_chinese_font(run, font_name="宋体", size=Pt(12), bold=bold)
    return para


def add_bullet_paragraph(doc, text, indent_level=0):
    """Add a bullet paragraph."""
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = para.paragraph_format
    pf.line_spacing = Pt(22)
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.left_indent = Cm(0.74 + indent_level * 0.74)
    pf.first_line_indent = Cm(-0.37)

    run = para.add_run("• " + text)
    set_chinese_font(run, font_name="宋体", size=Pt(12), bold=False)
    return para


def add_numbered_paragraph(doc, num, text):
    """Add a numbered paragraph."""
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = para.paragraph_format
    pf.line_spacing = Pt(22)
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.left_indent = Cm(0.74)
    pf.first_line_indent = Cm(-0.37)

    run = para.add_run(f"{num}. {text}")
    set_chinese_font(run, font_name="宋体", size=Pt(12), bold=False)
    return para


def add_page_break(doc):
    doc.add_page_break()


def generate_proposal():
    doc = Document()

    # Set default font for the document
    style = doc.styles['Normal']
    style.font.name = '宋体'
    style.font.size = Pt(12)
    style.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    # ==================== 封面页 ====================
    for _ in range(6):
        doc.add_paragraph()

    title_para = doc.add_paragraph()
    title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title_para.add_run("报告生成智能体（Report Agent）方案")
    set_chinese_font(title_run, font_name="方正小标宋简体", size=Pt(26), bold=True)
    title_para.paragraph_format.space_after = Pt(30)

    subtitle_para = doc.add_paragraph()
    subtitle_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle_run = subtitle_para.add_run("—— 单人内部报告生成工作台")
    set_chinese_font(subtitle_run, font_name="黑体", size=Pt(18), bold=True)
    subtitle_para.paragraph_format.space_after = Pt(60)

    for _ in range(4):
        doc.add_paragraph()

    info_para = doc.add_paragraph()
    info_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    info_run = info_para.add_run("编制日期：2026年5月27日")
    set_chinese_font(info_run, font_name="仿宋_GB2312", size=Pt(14), bold=False)
    info_para.paragraph_format.space_after = Pt(12)

    ver_para = doc.add_paragraph()
    ver_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    ver_run = ver_para.add_run("版本：v0.5.0")
    set_chinese_font(ver_run, font_name="仿宋_GB2312", size=Pt(14), bold=False)

    add_page_break(doc)

    # ==================== 目录 ====================
    toc_title = doc.add_paragraph()
    toc_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    toc_run = toc_title.add_run("目  录")
    set_chinese_font(toc_run, font_name="黑体", size=Pt(16), bold=True)
    toc_title.paragraph_format.space_after = Pt(20)

    toc_items = [
        ("第一章  项目概述", "1"),
        ("第二章  核心功能", "2"),
        ("第三章  技术架构", "4"),
        ("第四章  工作流程", "5"),
        ("第五章  当前进展", "6"),
        ("第六章  下一步计划", "7"),
    ]

    for item, page in toc_items:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf = p.paragraph_format
        pf.line_spacing = Pt(28)
        pf.space_before = Pt(6)
        pf.space_after = Pt(6)
        pf.first_line_indent = Cm(0)

        run1 = p.add_run(item)
        set_chinese_font(run1, font_name="宋体", size=Pt(14), bold=False)

        # Add tab leader dots
        tab_stops = pf.tab_stops
        tab_stops.add_tab_stop(Cm(15.5), alignment=WD_ALIGN_PARAGRAPH.RIGHT, leader=1)
        p.add_run("\t")

        run2 = p.add_run(page)
        set_chinese_font(run2, font_name="宋体", size=Pt(14), bold=False)

    add_page_break(doc)

    # ==================== 第一章 项目概述 ====================
    add_heading_custom(doc, "第一章  项目概述", level=1)

    add_heading_custom(doc, "一、项目背景与目标", level=2)
    add_body_paragraph(doc,
        "在当前信息爆炸的时代，企业和组织内部产生了大量的数据与文档。传统的报告撰写流程往往依赖人工"
        "逐字逐句地整理数据、分析趋势并撰写文本，效率低下且难以保证一致性。为了提升内部报告生成的效率，"
        "降低重复性劳动成本，本项目提出建设一套“报告生成智能体”（Report Agent）系统。"
    )
    add_body_paragraph(doc,
        "本项目的核心目标是：通过 Markdown 模板驱动的方式，将报告撰写流程从“纯手工”转变为“配置驱动、"
        "智能填充”，使业务人员能够专注于报告的逻辑与结构，而将数据检索、数值计算、文本生成等重复性工作"
        "交由系统自动完成。"
    )

    add_heading_custom(doc, "二、产品定位", level=2)
    add_body_paragraph(doc,
        "本项目当前处于第一阶段，定位为“单人内部报告生成工作台”。产品边界明确如下："
    )
    add_bullet_paragraph(doc,
        "优先发展后端报告生成能力，前端仅作为薄壳工作台，用于模板编辑、运行生成和查看近期结果。"
    )
    add_bullet_paragraph(doc,
        "不引入团队、工作区、任务中心等多用户平台概念，保持单用户、轻量级的使用体验。"
    )
    add_bullet_paragraph(doc,
        "后端 API 保持稳定，确保其他内部程序或脚本可直接调用，无需依赖前端界面。"
    )
    add_bullet_paragraph(doc,
        "扩展点仅设置在后端模型和 API 边界，保持当前阶段的简洁性。"
    )

    add_heading_custom(doc, "三、核心价值主张", level=2)
    add_body_paragraph(doc,
        "Report Agent 的核心价值在于“功能强、耦合低”。用户只需将 Markdown 报告草稿导入工作台，"
        "系统即可自动识别可生成段落并插入占位符，用户配置填充器参数后，通过 dry_run 反复预览和修正，"
        "最终一键生成符合中文公文格式的 DOCX 文档。整个流程无需编写代码，即可实现高度定制化的报告自动化。"
    )

    # ==================== 第二章 核心功能 ====================
    add_heading_custom(doc, "第二章  核心功能", level=1)

    add_heading_custom(doc, "一、Markdown 模板导入与编辑", level=2)
    add_body_paragraph(doc,
        "系统支持直接导入 Markdown 文件作为报告模板，并兼容 UTF-8、UTF-8 with BOM 以及 GB18030 等"
        "常见中文本地编码，确保中文报告草稿可直接导入工作台开始编辑。导入后的模板可在内置的 Monaco Editor"
        "中进行实时编辑，支持语法高亮和自动补全。"
    )

    add_heading_custom(doc, "二、智能占位符识别与自动分析", level=2)
    add_body_paragraph(doc,
        "系统内置 TemplateAnalyzer，可自动分析 Markdown 模板中的可生成段落，并智能插入占位符。"
        "占位符采用 {% name %} 或 {{ name }} 语法，支持默认参数和上下文感知。用户亦可手动调整占位符位置，"
        "实现精确控制。"
    )

    add_heading_custom(doc, "三、六种填充器类型（Filler）", level=2)
    add_body_paragraph(doc,
        "系统当前内置六种填充器类型，由统一注册表管理，前端仅消费 type + config，不与具体实现强耦合："
    )
    add_bullet_paragraph(doc, "LLM 填充器：调用大语言模型生成文本内容，支持 OpenAI-compatible API。")
    add_bullet_paragraph(doc, "RAG 填充器：基于 RAGFlow 检索相关知识片段并自动摘要。")
    add_bullet_paragraph(doc, "Calc 填充器：执行安全的数值计算，支持 pandas 表达式和 AST 白名单校验。")
    add_bullet_paragraph(doc, "Table 填充器：从 CSV/Excel/数据库读取数据并渲染为 Markdown 表格。")
    add_bullet_paragraph(doc, "DB 填充器：直接查询数据库并返回结构化结果。")
    add_bullet_paragraph(doc, "Image 填充器：插入图片资源到报告中。")

    add_heading_custom(doc, "四、上下文感知内容生成", level=2)
    add_body_paragraph(doc,
        "系统支持占位符之间的上下文传递。上游填充器的输出可作为下游填充器的输入参数，"
        "通过 Jinja2 模板渲染实现参数化配置。例如，Calc 节点计算出的营收数据可直接注入到 LLM 节点的"
        "Prompt 模板中，实现数据驱动的内容生成。"
    )

    add_heading_custom(doc, "五、预设提示词系统", level=2)
    add_body_paragraph(doc,
        "系统支持预设提示词模板（Prompt Template），用户可在 YAML 配置中定义不同场景的提示词风格。"
        "提示词模板采用 Jinja2 语法，可引用上游节点结果，实现动态上下文构建。"
    )

    add_heading_custom(doc, "六、实时预览与 dry_run", level=2)
    add_body_paragraph(doc,
        "系统提供 dry_run 运行模式，允许用户在未保存草稿的状态下直接执行预览。dry_run 返回渲染后的"
        "Markdown 文本、步骤日志和失败摘要，失败时保留上一次成功预览，便于用户迭代调试。"
    )

    add_heading_custom(doc, "七、DOCX 导出（符合中文公文格式）", level=2)
    add_body_paragraph(doc,
        "系统内置 MarkdownExporter，可将渲染后的 Markdown 文本导出为 DOCX 文档。导出器支持标题、段落、"
        "表格、列表、粗体/斜体等基础格式，并可通过配置指定中文字体（如宋体、黑体），确保输出文档符合"
        "中文公文排版规范。"
    )

    # ==================== 第三章 技术架构 ====================
    add_heading_custom(doc, "第三章  技术架构", level=1)

    add_heading_custom(doc, "一、后端技术栈", level=2)
    add_body_paragraph(doc,
        "后端采用 FastAPI + Python 3.10+ 构建，核心模块包括："
    )
    add_bullet_paragraph(doc, "FastAPI：高性能异步 Web 框架，提供 RESTful API 服务。")
    add_bullet_paragraph(doc, "Pydantic：数据校验与序列化，确保 API 入参类型安全。")
    add_bullet_paragraph(doc, "Jinja2：模板渲染引擎，支持占位符解析和参数化渲染。")
    add_bullet_paragraph(doc, "python-docx：DOCX 文档生成与格式控制。")
    add_bullet_paragraph(doc, "SQLite：轻量级数据持久化，存储 Templates、Profiles 和 Runs 资源。")
    add_bullet_paragraph(doc, "NetworkX：DAG 调度引擎，实现工作流节点的拓扑排序与并行执行。")

    add_heading_custom(doc, "二、前端技术栈", level=2)
    add_body_paragraph(doc,
        "前端采用 React 18 + Monaco Editor + Tailwind CSS 构建，定位为薄壳工作台："
    )
    add_bullet_paragraph(doc, "React 18：组件化 UI 框架，支持状态管理与副作用处理。")
    add_bullet_paragraph(doc, "Monaco Editor：VS Code 同款编辑器，提供 Markdown 语法高亮和编辑体验。")
    add_bullet_paragraph(doc, "Tailwind CSS：实用优先的 CSS 框架，快速构建响应式界面。")

    add_heading_custom(doc, "三、插件式 Filler 扩展模型", level=2)
    add_body_paragraph(doc,
        "系统采用装饰器模式的注册表机制实现插件化扩展。自定义填充器只需继承 BaseFiller 并使用"
        "@register_filler 装饰器注册，即可在模板配置中直接使用，无需修改核心调度逻辑。"
        "这一设计确保了“功能强、耦合低”的架构边界。"
    )

    add_heading_custom(doc, "四、工作台资源模型", level=2)
    add_body_paragraph(doc,
        "工作台围绕三类核心资源组织，所有操作均通过 RESTful API 完成："
    )
    add_bullet_paragraph(doc, "Templates（模板）：存储 Markdown 源码、占位符配置和示例参数。")
    add_bullet_paragraph(doc, "Profiles（配置集）：存储 LLM、RAGFlow、DB、Output 等外部服务的连接配置。")
    add_bullet_paragraph(doc, "Runs（运行记录）：记录每次 dry_run 或 generate 的执行状态、日志和输出路径。")

    # ==================== 第四章 工作流程 ====================
    add_heading_custom(doc, "第四章  工作流程", level=1)

    add_body_paragraph(doc, "Report Agent 的标准工作流程分为以下五个步骤：")

    add_heading_custom(doc, "步骤一：导入 Markdown 文件", level=2)
    add_body_paragraph(doc,
        "用户将已有的 Markdown 报告草稿导入工作台。系统支持 UTF-8、UTF-8 with BOM 和 GB18030 编码，"
        "自动识别文件编码并进行解码。"
    )

    add_heading_custom(doc, "步骤二：自动分析并插入占位符", level=2)
    add_body_paragraph(doc,
        "系统调用 TemplateAnalyzer 自动分析模板内容，识别可生成段落并插入占位符。"
        "用户可在 Monaco Editor 中直接修改模板，调整占位符位置或添加自定义占位符。"
    )

    add_heading_custom(doc, "步骤三：配置填充器参数", level=2)
    add_body_paragraph(doc,
        "在右侧检查区，用户为每个占位符配置对应的填充器类型和参数。例如，为 revenue_search 配置"
        "RAG 填充器并指定 dataset_id 和 top_k；为 executive_summary 配置 LLM 填充器并指定"
        "模型端点和提示词模板。"
    )

    add_heading_custom(doc, "步骤四：dry_run 预览", level=2)
    add_body_paragraph(doc,
        "用户执行 dry_run，系统在不保存模板的状态下运行生成流程，返回渲染后的 Markdown 预览、"
        "步骤日志和失败摘要。用户可根据预览结果修正模板或配置，反复迭代直至满意。"
    )

    add_heading_custom(doc, "步骤五：生成正式 DOCX", level=2)
    add_body_paragraph(doc,
        "确认预览无误后，用户保存模板并执行 generate 模式，系统生成最终的 DOCX 文档，"
        "保存至指定的输出目录，并在 Runs 列表中记录本次生成结果。"
    )

    # ==================== 第五章 当前进展 ====================
    add_heading_custom(doc, "第五章  当前进展", level=1)

    add_heading_custom(doc, "一、已完成的功能列表", level=2)
    add_body_paragraph(doc, "截至目前，项目已完成以下核心功能模块：")
    add_bullet_paragraph(doc, "项目脚手架与依赖管理（pyproject.toml、pytest 配置）。")
    add_bullet_paragraph(doc, "Pydantic 配置模型与数据校验系统。")
    add_bullet_paragraph(doc, "节点注册表与插件化扩展机制（装饰器模式）。")
    add_bullet_paragraph(doc, "异步 OpenAI-compatible LLM 客户端（支持 vLLM、llama.cpp 等）。")
    add_bullet_paragraph(doc, "异步 RAGFlow 检索客户端。")
    add_bullet_paragraph(doc, "内置节点实现：RAG、Calc、LLM、Condition、Merge。")
    add_bullet_paragraph(doc, "DAG 调度引擎（拓扑排序 + 并行分支执行）。")
    add_bullet_paragraph(doc, "Markdown 模板解析器（占位符提取与渲染）。")
    add_bullet_paragraph(doc, "安全计算引擎（AST 白名单校验的 safe_eval）。")
    add_bullet_paragraph(doc, "Markdown 到 DOCX 导出器（支持标题、表格、列表、内联格式）。")
    add_bullet_paragraph(doc, "命令行入口（report-agent generate）。")
    add_bullet_paragraph(doc, "FastAPI 服务端（/generate、/batch、/templates、/profiles、/runs 等 API）。")
    add_bullet_paragraph(doc, "单用户工作台资源管理（Templates/Profiles/Runs CRUD）。")
    add_bullet_paragraph(doc, "前端工作台（React + Monaco Editor + 三栏布局）。")

    add_heading_custom(doc, "二、测试覆盖率", level=2)
    add_body_paragraph(doc,
        "后端测试套件共计 119 个测试用例全部通过，涵盖配置校验、节点注册、客户端通信、"
        "DAG 调度、模板解析、安全计算、DOCX 导出、CLI 命令、API 接口等全链路功能。"
        "测试运行命令：pytest tests/ -v，当前状态：119 passed。"
    )

    add_heading_custom(doc, "三、前端构建状态", level=2)
    add_body_paragraph(doc,
        "前端项目使用 Vite 构建工具，当前构建状态正常。npm run build 可在约 1.12 秒内完成生产构建，"
        "输出包含完整的静态资源（JS、CSS、字体文件）。npm run lint 无报错，node 测试通过。"
    )

    # ==================== 第六章 下一步计划 ====================
    add_heading_custom(doc, "第六章  下一步计划", level=1)

    add_heading_custom(doc, "一、前端死代码清理", level=2)
    add_body_paragraph(doc,
        "移除早期前端壳层中不再使用的组件和 Hook，包括 useReportAgent、PreviewPanel、"
        "DocumentOutline、PlaceholderNavigator、PlaceholderPalette、PlaceholderChip 等文件，"
        "降低维护成本和解耦复杂度。"
    )

    add_heading_custom(doc, "二、文档更新", level=2)
    add_body_paragraph(doc,
        "重写根目录 README.md 和 frontend/README.md，使其准确描述当前单用户工作台的产品形态、"
        "前端布局、后端资源 API、运行时代理配置以及 filler/plugin 扩展点。"
    )

    add_heading_custom(doc, "三、性能优化", level=2)
    add_body_paragraph(doc,
        "优化 Markdown 上传解码性能、模板编译缓存策略以及前端大文件编辑时的渲染性能，"
        "确保工作台在处理复杂模板时依然保持流畅。"
    )

    add_heading_custom(doc, "四、更多 Filler 类型支持", level=2)
    add_body_paragraph(doc,
        "在现有六种填充器基础上，计划扩展 Chart（图表生成）、Web（网页抓取）、API（通用 HTTP 接口）"
        "等填充器类型，进一步丰富报告内容的自动化生成能力。"
    )

    add_body_paragraph(doc, "")
    add_body_paragraph(doc,
        "综上所述，Report Agent 项目已具备完整的报告生成能力，技术架构清晰，扩展机制完善。"
        "下一步将继续聚焦单用户工作台的可用性提升和代码质量优化，为后续多场景适配奠定坚实基础。",
        alignment=WD_ALIGN_PARAGRAPH.LEFT
    )

    # ==================== 页脚设置 ====================
    section = doc.sections[0]
    section.page_height = Cm(29.7)
    section.page_width = Cm(21.0)
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(3.17)
    section.right_margin = Cm(3.17)

    doc.save("D:\\code\\报告生成智能体\\proposal.docx")
    print("文档已生成：D:\\code\\报告生成智能体\\proposal.docx")


if __name__ == "__main__":
    generate_proposal()

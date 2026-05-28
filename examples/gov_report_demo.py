"""
政府工作报告生成演示脚本

展示多类型 filler 组合：
- calc: 从 CSV 读取具体经济指标数值
- table: 从 CSV 渲染指标汇总表格
- rag: 从知识库检索 + rerank（科技创新、新质生产力）
- llm: 生成综述类文本段落

一键完成：导入模板 -> 配置多类型 fillers -> 试运行 -> 生成 DOCX
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx

API_BASE = "http://localhost:8000"
TEMPLATE_PATH = Path(__file__).with_name("gov_report_template.md")
# Use workspace-relative path for source fields
DATA_CSV_RELPATH = "examples/data/gov_report_data.csv"


def build_fillings() -> dict:
    """构建多类型 filler 配置，展示 calc/table/rag/llm 组合。"""
    csv_source = DATA_CSV_RELPATH
    return {
        # ── 综述类：llm ──
        "economic_review": {
            "type": "llm",
            "prompt": "撰写2024年中国经济发展综述（200字），涵盖GDP增长、产业升级、内需消费等方面。",
            "system_prompt": "你是一位资深经济分析师，擅长撰写简洁有力的经济综述。",
        },
        "reform_opening": {
            "type": "llm",
            "prompt": "概述2024年改革开放重点举措（150字），包括营商环境优化、自贸区建设、外资准入等。",
            "system_prompt": "你是一位政策研究员。",
        },
        "livelihood_summary": {
            "type": "llm",
            "prompt": "总结2024年民生保障成效（150字），涵盖就业、医保、养老、住房等。",
            "system_prompt": "你是一位民生政策专家。",
        },
        "overall_requirements": {
            "type": "llm",
            "prompt": "撰写2025年政府工作总体要求（200字），包括稳增长、调结构、惠民生、防风险等基调。",
            "system_prompt": "你是一位政策研究员。",
        },
        "policy_orientation": {
            "type": "llm",
            "prompt": "阐述2025年宏观经济政策取向（200字），包括财政政策、货币政策、产业政策等。",
            "system_prompt": "你是一位宏观经济分析师。",
        },
        "consumption_investment": {
            "type": "llm",
            "prompt": "撰写2025年提振消费、提高投资效益的工作部署（200字）。",
            "system_prompt": "你是一位经济政策研究员。",
        },
        "education_science": {
            "type": "llm",
            "prompt": "概述深入实施科教兴国战略的重点任务（200字）。",
            "system_prompt": "你是一位教育科技政策专家。",
        },
        "reform_measures": {
            "type": "llm",
            "prompt": "描述推动标志性改革举措加快落地的具体方向（200字）。",
            "system_prompt": "你是一位政策研究员。",
        },
        "opening_up": {
            "type": "llm",
            "prompt": "概述扩大高水平对外开放的重点工作（200字）。",
            "system_prompt": "你是一位国际贸易政策专家。",
        },
        "risk_prevention": {
            "type": "llm",
            "prompt": "分析有效防范化解重点领域风险的措施（200字），涵盖金融、房地产、地方债务等。",
            "system_prompt": "你是一位风险管理专家。",
        },
        "rural_work": {
            "type": "llm",
            "prompt": "概述着力抓好'三农'工作的重点任务（200字），包括粮食安全、乡村振兴、农民增收等。",
            "system_prompt": "你是一位农业农村政策研究员。",
        },
        "urbanization": {
            "type": "llm",
            "prompt": "描述推进新型城镇化和区域协调发展的具体举措（200字）。",
            "system_prompt": "你是一位区域经济研究员。",
        },
        "green_development": {
            "type": "llm",
            "prompt": "概述协同推进降碳减污扩绿增长的重点工作（200字）。",
            "system_prompt": "你是一位生态环境政策专家。",
        },
        "livelihood_measures": {
            "type": "llm",
            "prompt": "描述加大保障和改善民生力度的具体举措（200字）。",
            "system_prompt": "你是一位民生政策研究员。",
        },
        # ── RAG 检索类：rag + rerank ──
        "tech_innovation": {
            "type": "rag",
            "query": "2024年中国科技创新重大突破和成就",
            "dataset_id": "tech_kb",
            "top_k": 10,
            "rerank_id": "default",  # 使用 RAGFlow 内置 rerank
            "post_process": {
                "system_prompt": "根据以下检索结果，撰写2024年科技创新综述（200字）：",
            },
        },
        "new_quality_productivity": {
            "type": "rag",
            "query": "因地制宜发展新质生产力的具体实践和案例",
            "dataset_id": "tech_kb",
            "top_k": 10,
            "rerank_id": "default",
            "post_process": {
                "system_prompt": "根据以下检索结果，撰写新质生产力发展综述（200字）：",
            },
        },
        # ── 计算类：calc（从 CSV 读取具体数值）──
        "gdp_actual": {
            "type": "calc",
            "source": csv_source,
            "source_type": "csv",
            "expression": "df.loc[df['指标']=='GDP增速', '2024年实际'].iloc[0]",
        },
        "unemployment_actual": {
            "type": "calc",
            "source": csv_source,
            "source_type": "csv",
            "expression": "df.loc[df['指标']=='城镇调查失业率', '2024年实际'].iloc[0]",
        },
        "cpi_actual": {
            "type": "calc",
            "source": csv_source,
            "source_type": "csv",
            "expression": "df.loc[df['指标']=='居民消费价格涨幅', '2024年实际'].iloc[0]",
        },
        "grain_actual": {
            "type": "calc",
            "source": csv_source,
            "source_type": "csv",
            "expression": "df.loc[df['指标']=='粮食产量', '2024年实际'].iloc[0] + '万亿斤左右'",
        },
        "energy_actual": {
            "type": "calc",
            "source": csv_source,
            "source_type": "csv",
            "expression": "df.loc[df['指标']=='单位GDP能耗降低', '2024年实际'].iloc[0]",
        },
        # ── 图表类：image（matplotlib 画图）──
        "gdp_chart": {
            "type": "image",
            "plot_type": "bar",
            "source": csv_source,
            "source_type": "csv",
            "x_column": "指标",
            "y_column": "2024年实际",
            "title": "2024年主要经济指标概览",
        },
        # ── 表格类：table（从 CSV 渲染指标汇总表格）──
        "key_data_summary": {
            "type": "table",
            "source": csv_source,
            "source_type": "csv",
            "max_rows": 20,
        },
    }


def main():
    if not TEMPLATE_PATH.exists():
        print(f"模板文件不存在: {TEMPLATE_PATH}")
        sys.exit(1)

    markdown = TEMPLATE_PATH.read_text(encoding="utf-8")
    fillings = build_fillings()

    with httpx.Client(base_url=API_BASE, timeout=30) as client:
        # 1. 健康检查
        resp = client.get("/health")
        print(f"[1/6] 健康检查: {resp.json()['status']}")

        # 2. 导入模板（不自动分析，直接编译）
        resp = client.post(
            "/import-template",
            data={
                "auto_analyze": "false",
            },
            files={"file": ("gov_report_template.md", markdown.encode("utf-8"), "text/markdown")},
        )
        imported = resp.json()
        print(f"[2/6] 导入模板完成")

        # 3. 保存为工作台模板
        payload = {
            "name": "2025年政府工作报告（多类型filler）",
            "markdown_source": imported["template"],
            "fillings": fillings,
            "example_params": {},
            "note": "展示 calc/table/rag/llm 组合使用",
        }
        resp = client.post("/templates", json=payload)
        template = resp.json()
        print(f"[3/6] 保存模板: ID={template['id']}, 版本={template['revision']}")

        # 4. 创建 LLM 配置方案
        profile_resp = client.post(
            "/profiles",
            json={
                "name": "演示 Mock LLM",
                "type": "llm",
                "config": {"mock_mode": True, "llm_model": "qwen-test"},
            },
        )
        llm_profile = profile_resp.json()
        print(f"[4/6] 创建 LLM 配置: ID={llm_profile['id']}")

        # 5. 创建输出配置方案
        output_resp = client.post(
            "/profiles",
            json={
                "name": "演示输出",
                "type": "output",
                "config": {"output_dir": "reports/gov_demo"},
            },
        )
        output_profile = output_resp.json()
        print(f"[5/6] 创建输出配置: ID={output_profile['id']}")

        # 6. 试运行（dry_run，展示多类型填充结果）
        run_resp = client.post(
            "/runs",
            json={
                "mode": "dry_run",
                "template_id": template["id"],
                "profile_ids": [llm_profile["id"]],
                "input_params": {},
            },
        )
        run = run_resp.json()
        print(f"[6/6] 试运行结果: status={run['status']}")

        if run["status"] == "succeeded":
            rendered = run["rendered_markdown"]
            print(f"\n渲染预览（前800字符）：")
            print(rendered[:800] + "...")

            # 7. 正式生成
            print("\n正在生成 DOCX...")
            gen_resp = client.post(
                "/runs",
                json={
                    "mode": "generate",
                    "template_id": template["id"],
                    "profile_ids": [llm_profile["id"], output_profile["id"]],
                    "input_params": {},
                },
            )
            gen = gen_resp.json()
            print(f"生成结果: status={gen['status']}, 文件={gen.get('output_relpath', 'N/A')}")
        else:
            print(f"试运行失败: {run.get('error_summary', '未知错误')}")
            sys.exit(1)

    print("\n演示完成！")


if __name__ == "__main__":
    main()

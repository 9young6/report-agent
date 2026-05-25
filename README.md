# Report Agent

配置驱动的报告生成智能体。通过 YAML 配置文件定义每个占位符的填充逻辑，支持 RAG 检索、数值计算、LLM 生成三种内容来源，最终导出 DOCX。

**核心原则**：拿到手就能跑，不依赖任何外部服务；接入真实服务只需改 endpoint。

## 快速开始（零外部依赖）

```bash
# 安装
pip install -e ".[dev]"

# 第一步：mock 模式跑通全流程（不需要 RAGFlow 或 vLLM）
report-agent generate \
  --config examples/config.yaml \
  --template examples/template.md \
  --output report.docx
```

编辑 `examples/config.yaml`，取消注释 `mock_mode: true`，即可看到完整生成流程和 DOCX 输出。

## 接入真实服务

修改 `config.yaml` 中的服务端点：

```yaml
ragflow_endpoint: http://192.168.1.100:9380   # 你的 RAGFlow 地址
llm_endpoint: http://192.168.1.101:8000/v1    # 你的 vLLM/llama.cpp 地址
llm_model: qwen-72b

# mock_mode: false  # 关闭 mock，使用真实服务
```

## 三种填充类型

### 1. RAG 检索 + LLM 润色

```yaml
fillings:
  营收情况:
    type: rag
    query: 近三年营收情况
    dataset_id: financial_reports
    top_k: 3
    post_process:
      system_prompt: "根据以下检索结果，用正式报告语言总结"
```

### 2. 数值计算 + LLM 核实

```yaml
  增长率:
    type: calc
    source: examples/data/finance.csv
    source_type: csv          # 支持 csv / excel / sql
    expression: "df['revenue'].sum()"
    post_process:
      system_prompt: "以下计算结果是否逻辑自洽？请说明"
```

### 3. 纯 LLM 改写

```yaml
  总结:
    type: llm
    prompt: "根据营收{{营收情况}}和增长率{{增长率}}%，写管理层评述"
    system_prompt: "你是财务分析师"
```

## 热插拔能力

| 操作 | 是否需要改代码 | 怎么做 |
|---|---|---|
| 换报告模板 | ❌ 不需要 | `--template` 参数 |
| 换数据源 | ❌ 不需要 | 改 YAML 里的 `source` / `dataset_id` |
| 换 LLM 模型 | ❌ 不需要 | 改 YAML 里的 `llm_endpoint` / `llm_model` |
| 换 prompt 风格 | ❌ 不需要 | 改 YAML 里的 `system_prompt` / `prompt` |
| 新增占位符 | ❌ 不需要 | 模板加 `{% 新占位符 %}`，YAML 加对应配置 |
| 切换 mock/真实 | ❌ 不需要 | YAML 里改 `mock_mode` |

## 运行测试

```bash
pytest tests/ -v
```

## 技术栈

- Python 3.10+
- httpx（异步 HTTP 客户端）
- pandas + SQLAlchemy（数据计算）
- python-docx（DOCX 导出，支持中文字体）
- Jinja2（模板渲染）

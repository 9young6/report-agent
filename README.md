# Report Agent

配置驱动的报告生成智能体。通过 Markdown 模板 + YAML 配置定义占位符填充逻辑，支持 RAG 检索、数值计算、LLM 生成、数据表格、图片嵌入等多种内容来源，最终导出符合中文公文格式的 DOCX。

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
# image_endpoint: http://192.168.1.102:8000/v1  # 图片生成 API（可选）

# mock_mode: false  # 关闭 mock，使用真实服务
```

也支持通过环境变量覆盖：

```bash
export RAGFLOW_ENDPOINT=http://192.168.1.100:9380
export LLM_ENDPOINT=http://192.168.1.101:8000/v1
export LLM_API_KEY=sk-xxx
export LLM_MODEL=qwen-72b
```

## 填充类型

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

### 2. 数值计算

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

### 4. 数据表格

```yaml
  财务数据表:
    type: table
    source: examples/data/finance.csv
    source_type: csv
    columns: [year, revenue, profit]  # 可选：筛选列
    max_rows: 10                      # 可选：限制行数
```

### 5. 图片嵌入

```yaml
  走势图:
    type: image
    source: https://example.com/chart.png   # 或本地相对路径
    alt: 营收走势图
    width: "5.0"
```

### 6. 数据库查询

```yaml
  用户统计:
    type: db
    connection_string: "sqlite:///data.db"
    query: "SELECT COUNT(*) as total FROM users"
    output_format: markdown   # 可选：markdown / json / string
```

## 智能分析（自动占位符）

系统内置 **TemplateAnalyzer**，用 LLM 自动分析纯 Markdown 报告，识别哪些段落需要动态生成，并推荐合适的 filler 类型：

```python
from report_agent.core.analyzer import TemplateAnalyzer

analyzer = TemplateAnalyzer(llm_endpoint="...")
result = await analyzer.analyze("""
# 行业分析报告

## 行业趋势

当前行业正处于快速发展阶段...
""")
# result["template"] -> 插入 {% 占位符 %} 后的 Markdown
# result["fillings"] -> 自动生成的配置草案
```

Mock 模式下使用启发式规则：自动识别长段落并建议 `llm` 类型占位。

### 预设提示词系统

内置按场景分类的 system_prompt 模板，自动注入到 RAG/LLM 配置：

| 场景 | filler 类型 | 预设角色 |
|------|-----------|---------|
| `industry_trend` | rag | 资深行业分析师 |
| `competitive_landscape` | rag | 战略咨询顾问 |
| `technology_review` | rag | 技术领域专家 |
| `policy_analysis` | rag | 政策研究专家 |
| `executive_summary` | llm | 资深财务/战略分析师 |
| `conclusion` | llm | CEO 战略顾问 |
| `risk_assessment` | llm | 风险管理专家 |
| `market_analysis` | llm | 市场研究专家 |

场景标识在 fillings 中用 `scene` 字段指定，不指定则使用 `default`。

### 上下文感知生成

`TemplateParser` 在解析占位符时，自动提取占位符前后各 N 行文本作为 `_context` 注入 filler。RAG/LLM filler 生成内容时，将上下文拼入 system_prompt：

```
你正在撰写报告中的以下段落，请严格匹配上下文风格和格式：

【前文】
## 第三章 行业趋势分析

【你的任务】
基于检索结果，撰写...

【后文】
## 第四章 竞争格局
```

这让 LLM 能够感知章节位置和前后风格，输出与报告整体一致的段落。

## 模板持久化

分析后的模板和 fillings 配置可以持久化保存到 `templates/` 目录（YAML 格式）：

```python
from report_agent.core.template_store import TemplateStore

store = TemplateStore()
filepath = store.save(template, fillings, name="my_report")
record = store.load(filepath.name)
```

## 批量生成

```bash
report-agent batch \
  --config examples/config.yaml \
  --template examples/template.md \
  --output-dir reports/
```

在 YAML 中定义参数矩阵：

```yaml
batch:
  params:
    region: ["华东", "华北"]
    year: [2023, 2024]
  output_pattern: "report_{{region}}_{{year}}.docx"
```

## 启动 API 服务

```bash
report-agent serve --host 0.0.0.0 --port 8000
```

端点：
- `POST /generate` — 单报告生成
- `POST /batch` — 批量生成
- `POST /analyze-template` — 智能分析 Markdown，自动插入占位符
- `POST /import-template` — 上传 Markdown 文件并分析
- `GET /templates` — 列出已保存模板
- `POST /templates/save` — 保存模板
- `GET /templates/{filename}` — 加载指定模板
- `DELETE /templates/{filename}` — 删除模板
- `GET /health` — 健康检查
- `GET /fillers` — 列出已注册的填充类型

## Web 前端（可视化编辑器）

基于 React + Monaco Editor 的可视化编辑界面：

- **Markdown 模板编辑**，占位符自动高亮（按类型着色）
- **导入 Markdown 文件** — 上传 .md 文件，系统自动分析并插入占位符
- **智能分析** — 对当前编辑器内容自动识别需生成的段落
- **占位符导航面板**，一键跳转定位
- **占位符模板库**，快速插入
- **动态配置表单**（6 种 filler 类型）
- **实时预览**（dry_run）
- **模板保存/加载** — 持久化保存到后端，随时复用
- **一键生成 DOCX**（符合中文公文格式：宋体、三号标题、固定 22 磅行距）

### 启动前端

```bash
cd frontend
npm install
npm run dev
```

浏览器打开 `http://localhost:5173`，前端自动代理 API 请求到 `http://localhost:8000`。

### 占位符颜色规范

| 类型 | 颜色 | 说明 |
|------|------|------|
| `llm` | 天蓝 `#60A5FA` | LLM 生成 |
| `rag` | 紫罗兰 `#A78BFA` | RAG 检索 |
| `calc` | 琥珀 `#FBBF24` | 数值计算 |
| `table` | 翠绿 `#34D399` | 数据表格 |
| `db` | 玫瑰 `#FB7185` | 数据库查询 |
| `image` | 青色 `#22D3EE` | 图片 |
| 未配置 | 灰色 `#6B7280` | 占位符未配置类型 |

## 热插拔能力

自定义 filler 无需修改核心代码：

```python
from report_agent import register_filler, BaseFiller

@register_filler("weather")
class WeatherFiller(BaseFiller):
    async def fill(self, name: str, config: dict) -> str:
        return f"天气: {config.get('city', '北京')}"
```

YAML 中直接使用 `type: weather`。

## 运行测试

```bash
pytest tests/ -v
```

## 技术栈

**后端**：
- Python 3.10+
- FastAPI + uvicorn（API 服务层）
- httpx（异步 HTTP 客户端）
- pandas + SQLAlchemy（数据计算）
- python-docx（DOCX 导出，支持中文字体）
- Jinja2（模板渲染，批量参数矩阵）
- AST 沙箱（安全表达式求值）

**前端**：
- React 18 + Vite
- Tailwind CSS
- Monaco Editor（占位符自定义 decoration 高亮）
- react-markdown + remark-gfm（实时预览）
- lucide-react（图标）

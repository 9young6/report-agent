# Report Agent

通用配置驱动的报告生成智能体。通过 YAML 配置定义工作流，自动填充 Markdown 模板中的占位符，支持 RAG 检索、数值计算、LLM 生成三种内容来源，最终导出 DOCX。

## 核心特性

- **配置驱动**：YAML 定义节点、边、Prompt，无需改代码即可适配新场景
- **插件化节点**：内置 RAG/Calc/LLM/Condition/Merge 节点，扩展新节点只需继承 BaseNode + 装饰器
- **并行执行**：DAG 调度自动并行化无依赖分支
- **模板约束**：Markdown 模板中的 `{% node_id %}` 占位符确保报告结构可控
- **多模型路由**：不同节点可指向不同 LLM 端点（vLLM / llama.cpp）
- **计算安全**：AST 验证的安全表达式引擎，支持 CSV/Excel/SQL 数据源

## 快速开始

```bash
# 安装
pip install -e ".[dev]"

# 生成报告
report-agent generate \
  --config config/workflow.yaml \
  --template examples/template.md \
  --output report.docx \
  --verbose
```

## 工作流配置示例

见 `config/workflow.yaml`。关键概念：

- `nodes`: 定义能力节点，每个节点有 `id`, `type`, `config`
- `edges`: 定义数据流向，`from` → `to`
- `prompt_template`: LLM 节点支持 Jinja2 模板，引用上游结果

### 节点类型

| 类型 | 说明 | 典型配置 |
|---|---|---|
| `rag` | RAGFlow 检索 | `endpoint`, `dataset_id`, `top_k`, `query` |
| `calc` | 数值计算 | `source`, `source_type` (csv/excel/sql), `expression` |
| `llm` | LLM 生成 | `endpoint`, `model`, `temperature`, `prompt_template` |
| `condition` | 条件分支 | `expression` |
| `merge` | 多路合并 | `template` |

### 模板占位符语法

```markdown
# 报告标题

{% revenue_search query="近三年营收" top_k="5" %}

2023年营收为 {% revenue_calc %} 亿元。

{% summary | default("待补充") %}
```

## 扩展节点

```python
from report_agent.nodes.base import BaseNode
from report_agent.core.registry import register_node

@register_node("weather")
class WeatherNode(BaseNode):
    async def execute(self, inputs):
        city = self.config.get("city", "Beijing")
        # call weather API...
        return {"result": "Sunny 25C"}
```

然后在 YAML 中直接使用 `type: weather`。

## 运行测试

```bash
pytest tests/ -v
```

## 技术栈

- Python 3.10+
- Pydantic v2（配置校验）
- NetworkX（DAG 调度）
- Jinja2（模板渲染）
- httpx（异步 HTTP 客户端）
- pandas + SQLAlchemy（数据计算）
- python-docx（DOCX 导出）

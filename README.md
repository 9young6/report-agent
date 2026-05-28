# Report Agent

单人使用的报告生成工作台。核心流程不是“先配平台”，而是直接把 Markdown 报告草稿导进来，标注占位符、配置填充器、反复 `dry_run`，确认预览和步骤日志，再生成正式 DOCX。

## 当前产品形态

### 工作台目标

这个项目当前围绕三个后端资源组织：

- `templates`
- `profiles`
- `runs`

前端是一个薄壳工作台，不引入团队、工作区、任务中心这类平台概念。

### 主工作流

1. 导入 Markdown 文件
2. 自动分析可生成段落并插入占位符
3. 在编辑器里直接修改模板
4. 在右侧检查区配置 placeholder filler、运行参数和 profile
5. 执行 `dry_run`
6. 在底部 `Preview Dock` 查看预览和步骤日志
7. 修正模板或配置后再次运行
8. 保存模板并生成最终 DOCX

### 前端布局

- 左侧：`Templates` + `Recent Runs`
- 中间：Markdown 编辑器 + 命令带 + `Preview Dock`
- 右侧：`Template` / `Run Setup` / `Run History`

## 快速开始

### 后端

```bash
pip install -e ".[dev]"
report-agent serve --host 127.0.0.1 --port 8000 --reload
```

如果本机 `8000` 已被占用，换一个端口即可，例如：

```bash
report-agent serve --host 127.0.0.1 --port 8001 --reload
```

### 前端

```bash
cd frontend
npm install
npm run dev
```

默认情况下，前端通过 `/api` 代理到 `http://localhost:8000`。如果后端改了端口，启动前端时显式指定：

```bash
VITE_API_PROXY_TARGET=http://127.0.0.1:8001 npm run dev
```

Windows PowerShell:

```powershell
$env:VITE_API_PROXY_TARGET='http://127.0.0.1:8001'
npm run dev
```

## Markdown 导入

`/import-template` 现在支持以下编码的 Markdown 文件：

- UTF-8
- UTF-8 with BOM
- GB18030（兼容常见中文本地编码）

这保证了中文报告草稿可以直接导入工作台开始编辑。

## 运行模式

### `dry_run`

- 允许未保存草稿直接执行
- 请求走 `POST /runs`，`mode: dry_run`
- 返回渲染后的 Markdown、步骤日志和失败摘要
- 失败时保留上一次成功预览

### `generate`

- 需要当前模板已经保存为资源
- 请求走 `POST /runs`，`mode: generate`
- 返回生成记录和最终 `output_relpath`

## 资源 API

### Templates

- `GET /templates`
- `POST /templates`
- `GET /templates/{id}`
- `PUT /templates/{id}`
- `DELETE /templates/{id}`

### Profiles

- `GET /profiles`
- `POST /profiles`
- `GET /profiles/{id}`
- `PUT /profiles/{id}`
- `DELETE /profiles/{id}`

### Runs

- `GET /runs`
- `GET /runs/{id}`
- `POST /runs`

### Template helpers

- `POST /templates/compile`
- `POST /templates/analyze`
- `POST /import-template`

兼容性接口仍然保留在后端，但前端主路径已经切到上面这组资源接口。

## Filler 类型

当前内置 filler：

- `llm` — 文本生成（连接 vLLM、llama.cpp 等 OpenAI 兼容端点）
- `rag` — RAG 检索，使用官方 [ragflow-sdk](https://github.com/infiniflow/ragflow)，支持 `rerank_id` 重排
- `calc` — 数值计算（numexpr 引擎，支持从 CSV/Excel/SQL 读取 DataFrame 后计算）
- `table` — 表格渲染（支持 CSV/Excel/SQL 直接读取并渲染 Markdown 表格）
- `db` — 只读 SQL 查询（支持输出为 Markdown 表格、JSON、字符串）
- `image` — 数据图表（matplotlib 渲染，支持 line/bar/pie/scatter，从 CSV/Excel/SQL 读取数据）

这些 filler 由统一注册表管理，前端只消费 `type + config`，不和具体实现强耦合。

## 热插拔扩展

自定义 filler 不需要改核心调度逻辑，只要注册即可：

```python
from report_agent import BaseFiller, register_filler


@register_filler("weather")
class WeatherFiller(BaseFiller):
    async def fill(self, name: str, config: dict) -> str:
        return f"天气：{config.get('city', '北京')}"
```

然后在模板配置中直接使用：

```yaml
fillings:
  weather_summary:
    type: weather
    city: 上海
```

这就是当前项目“功能强，但耦合低”的主要边界之一：扩展发生在模型和注册表边界，不把壳层绑死在单一业务流里。

## 示例

- 示例模板：`examples/template.md`
- 复杂模板：`examples/complex_template.md`
- 示例配置：`examples/config.yaml`

## 测试与验证

后端：

```bash
pytest tests/ -v
```

前端：

```bash
cd frontend
npm run lint
npm run build
node --test tests/*.test.js
```

## 代码边界

### 后端

- `src/report_agent/core/`: 模板编译、导出、计算、存储
- `src/report_agent/fillers/`: filler 注册和实现
- `src/report_agent/clients/`: 外部服务适配
- `src/report_agent/api/server.py`: FastAPI 服务与工作台资源 API

### 前端

- `frontend/src/App.jsx`: 工作台壳层
- `frontend/src/api/workbenchClient.js`: 资源 API 客户端
- `frontend/src/workbench/state.js`: 运行请求和工作台状态规则
- `frontend/src/components/workbench/`: 运行相关工作台组件
- `frontend/src/components/config/`: filler 配置表单

## 维护说明

当前代码清理和收口方案记录在：

- `docs/workbench-maintenance-plan.md`
- `docs/superpowers/specs/2026-05-26-frontend-workbench-wrapup-design.md`

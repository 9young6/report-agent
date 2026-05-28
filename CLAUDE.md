# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

报告生成智能体 — 单用户内部工具（一期阶段）。用户编写带 `{% 占位符 %}` 语法的 Markdown 模板，配置填充类型（LLM、RAG、计算、表格、数据库、图表、流水线），然后生成 DOCX 报告。后端优先：优先实现能力和稳定 API，前端只是轻量工作台。

## 常用命令

### 后端
```bash
pip install -e ".[dev]"           # 安装（可编辑模式 + 开发工具）
pytest tests/ -v                  # 运行全部测试（asyncio_mode=auto）
pytest tests/test_parser.py -v    # 运行单个测试文件
report-agent serve --host 127.0.0.1 --port 8000 --reload   # 启动 API 服务
report-agent generate -c examples/config.yaml -t examples/template.md -o report.docx
```

### 前端
```bash
cd frontend && npm install
npm run dev       # Vite 开发服务器（/api 代理到后端）
npm run build     # 生产构建
npm run lint      # ESLint 检查
```

## 架构

### 报告生成流程
`TemplateCompiler`（编译作者语法 → 干净模板 + 填充配置）→ `TemplateParser`（提取 `{% id %}` 占位符及上下文）→ `ReportGenerator`（交叉校验，通过注册表分发到各 filler）→ `MarkdownExporter`（Markdown → DOCX，国公文格式）。

### 核心模块
- **`generator.py`** — 编排器。编译、解析、分发填充、导出。
- **`core/template_compiler.py`** — 解析 `{% name param='value' %}` + 相邻的 ` ```report-agent ``` ` YAML 块，输出 `CompileResult`。
- **`core/parser.py`** — 提取占位符，捕获上下文行，支持默认值和内联参数。
- **`core/exporter.py`** — Markdown → DOCX（宋体、国公文页边距、标题样式、表格、图片）。
- **`core/workbench_store.py`** — SQLite（WAL 模式）存储模板、配置档案、运行记录。默认路径 `reports/workbench.sqlite3`。
- **`core/template_store.py`** — 旧版 YAML 文件持久化，存储在 `templates/` 目录。
- **`core/security.py`** — 路径遍历防护、SQL 查询仅允许 SELECT。
- **`fillers/registry.py`** — 装饰器插件系统：`@register_filler("name")`。
- **`fillers/base.py`** — `BaseFiller` 抽象基类：`async fill(name, config) -> str`。
- **`clients/llm_client.py`** — 异步 httpx 客户端，兼容 OpenAI 接口（支持 mock 模式）。
- **`clients/ragflow_client.py`** — 异步 httpx 客户端，对接 RAGFlow 检索 API。

### Filler 扩展方式
继承 `BaseFiller`，加 `@register_filler("name")` 装饰器，在 `fillers/__init__.py` 中添加导入即可。内置类型：`llm`、`rag`、`calc`、`table`、`db`、`image`、`pipeline`。

### API 层（`api/server.py`）
FastAPI 应用，三类资源：模板（CRUD + 编译 + 分析）、配置档案（连接配置）、运行记录（dry_run / generate，存储快照和步骤日志）。旧版端点：`/generate`、`/batch`、`/health`、`/fillers`。

### 前端（`frontend/`）
React 19 + Monaco Editor + Tailwind。三栏布局：左侧（模板/运行列表）、中间（编辑器 + 预览）、右侧（配置面板）。API 客户端在 `api/workbenchClient.js`，通过 Vite 开发服务器代理。

## 编码风格

- Python：4 空格缩进，类型注解，函数/模块用 `snake_case`，类用 `PascalCase`
- 前端：ES 模块，React 函数组件，组件文件 `PascalCase`，hooks/工具函数 `camelCase`
- 优先遵循已有模式，再引入新风格

## 测试

- `pytest` + `pytest-asyncio`（auto 模式）+ `respx` 做 HTTP mock
- 测试文件与模块对应：`tests/test_<module>.py`
- 解析器、filler、客户端优先写单元测试；CLI/API 行为变化时加集成测试

## 提交规范

Conventional Commits 格式：`feat:`、`fix:`、`refactor:`、`docs:`、`test:`。主题行简短祈使句。

## 安全

代码中不放真实密钥或内网地址，从 `.env.example` 起步。新增文件写入流程须通过 `core/security.py` 校验输出路径。

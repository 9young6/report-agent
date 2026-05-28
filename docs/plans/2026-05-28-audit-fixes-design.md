# 全量代码审计修复设计

日期: 2026-05-28

## 概述

对 report_agent 后端进行全量代码审计，发现 15 个问题（1 Critical、4 High、5 Medium、5 Low），一次性批量修复。

## 修复清单

### 第一组：`core/patterns.py` — Critical

**问题**：`PlaceholderMatch` 的 `start()` / `end()` 方法与 frozen dataclass 字段同名，导致无限递归或 TypeError。

**修复**：删除两个方法（第 27-31 行）。frozen dataclass 的字段本身即可直接访问（`match.start` → int），无需额外方法。调用方均直接用属性访问，无需修改。

### 第二组：`fillers/registry.py` — High

**问题**：`get_schema` / `list_schemas` 使用 `Any` 但未导入，运行时 `NameError`。

**修复**：第 4 行改为 `from typing import Any, Type`。

### 第三组：`core/security.py` — 3 个 High

| # | 问题 | 修复 |
|---|------|------|
| 1 | SQL 注释剥离后绕过关键词检查 | 在剥离注释前后均检查危险关键词 |
| 2 | `_DANGEROUS_KEYWORDS` 缺少 `INTO`, `SET`, `CALL`, `SHOW` | 补充进 frozenset |
| 3 | `validate_output_path` 默认 `base_dir=None` 无目录边界 | 改为必须传 `base_dir`；调用方（`server.py`、`cli.py`、`batch.py`）补齐参数 |

### 第四组：`fillers/image_filler.py` — High

**问题**：`output_dir` 来自用户配置，直接 `mkdir` + `savefig`，无路径校验。

**修复**：读取 `output_dir` 后调用 `validate_output_path(output_dir, base_dir)` 校验。`base_dir` 从 generator 的工作目录获取。

### 第五组：`core/calc.py` — Medium

**问题**：`safe_eval` 允许任意 `ast.Attribute` 方法调用，危险方法（`to_csv`、`eval`、`apply`）可执行。

**修复**：增加方法白名单（`sum`, `mean`, `min`, `max`, `count`, `std`, `median`, `describe`, `round`, `abs`, `sort_values`, `head`, `tail`, `iloc`, `loc`, `isin`, `fillna`, `dropna`, `groupby`, `agg`, `unique`, `nunique`, `value_counts`, `astype`, `to_dict`, `to_list`, `items`, `keys`, `values`），不在白名单的抛 `SyntaxError`。

### 第六组：`fillers/data_source.py` — Medium

**问题**：SQL 连接串直接传 `create_engine`，无协议限制。

**修复**：增加校验，只允许 `sqlite`、`postgresql`、`mysql`、`mssql` 协议；拒绝含危险参数（`allow_local_infile`、`local_infile`、`load_file`）的连接串。

### 第七组：其他修复

| 文件 | 问题 | 修复 |
|------|------|------|
| `core/parser.py:133` | `ValueError` 应为 `ReportGenerationError` | 改异常类型 |
| `fillers/db_filler.py:53` | 返回类型标注是 `str`，实际可返回 `FillerResult` | 改为 `str \| FillerResult` |
| `batch.py:117` | `_render_value` 每次新建 `SandboxedEnvironment` | 复用实例级 `_render_env` |
| `core/parser.py:86` | `render()` 重复调用 `find_placeholders` | 缓存 parse 结果供 render 复用 |
| `core/template_compiler.py:19` | `SUPPORTED_AUTHOR_TYPES` 永远为空 | 删除该变量，直接走 `_schema_from_registry` |
| `fillers/image_filler.py` | 图表 PNG 从不清理 | 在 generator 末尾加入临时文件清理 |

## 不在此次范围

- `llm_filler.py` Jinja2 沙箱注入（沙箱已提供足够防护，且已知 CVE 已修复）
- 线程安全问题（单用户工具，uvicorn 单 worker 即安全）
- `clients/__init__.py` 导出空（风格问题，非 bug）

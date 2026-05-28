# 前端重构 + 后端 API 简化设计

日期: 2026-05-28

## 概述

将现有三栏工作台重构为编辑器优先的单页面应用，参考 Craft/Typora 的设计理念。同时简化后端 API，合并冗余端点，去除不必要的 Profile 抽象。

## 设计目标

- **编辑器优先**：内容占满视口，UI 元素尽量隐形
- **导入驱动**：导入 → AI 分析 → 编辑配置 → 一键生成
- **零配置启动**：不需要预先创建 profile 或配置，打开即用
- **视觉精致**：暖白背景 + 衬线正文 + 低对比度 UI，像在用专业编辑器

---

## 第 1 节：布局与导航

### 整体布局

单页面，编辑器占满视口：

```
+----------------------------------------------------------+
|  [≡] Report Agent    [导入文件▼] [模板库]      [运行记录] [⚙] |
+----------------------------------------------------------+
|                                                            |
|                    编辑器区域（100%）                        |
|                                                            |
|     # 月度运营报告                                          |
|                                                            |
|     ## 业务概览                                             |
|     {% summary %}  ← 蓝色 inline 芯片                      |
|                                                            |
|     ## 数据分析                                             |
|     {% data_table %}  ← 绿色 inline 芯片                   |
|                                                            |
+----------------------------------------------------------+
|  [  底部浮动栏：试运行  |  生成 DOCX  |  状态指示  ]        |
+----------------------------------------------------------+
```

### 顶部导航（5 个元素）

- 左侧：汉堡菜单（打开模板库侧边栏）+ 产品名 "Report Agent"
- 中间：[导入文件] 下拉按钮（导入 .md / .docx / 粘贴文本）
- 右侧：[运行记录] 抽屉按钮 + [设置] 齿轮

### 侧边栏（左侧滑出，280px）

- 模板库列表，点击加载模板到编辑器
- 顶部搜索框
- 底部 [新建空白模板]

### 设置面板（右侧滑出，360px）

合并 profile 配置为单一面板：LLM 设置、RAG 设置、输出设置。不再需要单独的 "profile" 概念。

### 底部浮动栏（始终可见）

- 左侧：[试运行] [生成 DOCX] 按钮
- 中间：运行状态（空闲/运行中/成功/失败）
- 右侧：上次运行时间 + 下载链接

---

## 第 2 节：导入驱动工作流

### 2.1 导入入口

[导入文件] 按钮下拉三个选项：
- **导入 Markdown** — 文件选择器，.md / .txt
- **导入 Word** — 文件选择器，.docx（后端转 Markdown）
- **粘贴文本** — 弹出 textarea，粘贴后直接分析

### 2.2 AI 分析流程

导入后自动触发分析（不需手动点按钮）：

```
导入文件
  ↓
后端 /api/analyze（合并 analyze + import-template）
  ↓
返回：带 {% placeholder %} 标注的 Markdown + 预填的 fillings 配置
  ↓
编辑器显示标注后的文本，占位符显示为 inline 芯片
  ↓
用户逐个点击芯片，检查/修改配置
  ↓
一键生成
```

### 2.3 占位符配置交互

点击 inline 占位符芯片 → 右侧滑出配置面板（320px）：

- **默认类型自动推断**：AI 分析时已推断类型，用户只需检查
- **最少必填字段**：LLM 只需 prompt，RAG 只需 query + dataset
- **高级选项折叠**：不常用字段（max_prompt_length、context_mode）藏在折叠区
- **配置即时保存**到编辑器的 report-agent 代码块中（已有机制）

### 2.4 生成流程

底部浮动栏的 [生成 DOCX] 按钮：
1. 点击 → 后端验证配置完整性
2. 如果有未配置的占位符 → 弹出提示列表，点击跳转到对应芯片
3. 验证通过 → 后台生成，底部栏显示进度
4. 完成 → 底部栏显示 [下载] 按钮 + 成功提示

**不再需要**：手动保存模板、手动创建 profile、手动选 profile、填 JSON 参数。

---

## 第 3 节：视觉设计

### 3.1 设计语言

参考 Craft/Typora 的视觉风格：
- **内容优先**：编辑器内容是主角，UI 元素尽量隐形
- **大量留白**：内容区域两侧有 120px padding，像在阅读一本书
- **极低对比度 UI**：边框、按钮、标签都用浅灰色，不抢注意力
- **高可读性正文**：16px 正文，1.8 行高，衬线字体（Noto Serif SC）

### 3.2 颜色方案

```css
/* 浅色主题（默认） */
--bg:         #FAFAF9;     /* 页面背景，暖白 */
--surface:    #FFFFFF;     /* 卡片/面板背景 */
--border:     #E8E5E0;     /* 边框，极淡 */
--text:       #1A1A1A;     /* 正文，接近黑 */
--text-muted: #8C8C8C;     /* 次要文字 */
--accent:     #2563EB;     /* 主强调色，蓝 */
--success:    #16A34A;     /* 成功，绿 */
--warning:    #D97706;     /* 警告，橙 */
--error:      #DC2626;     /* 错误，红 */

/* 占位符芯片颜色（按类型） */
--chip-llm:   #DBEAFE;     /* 浅蓝 */
--chip-rag:   #D1FAE5;     /* 浅绿 */
--chip-calc:  #FEF3C7;     /* 浅黄 */
--chip-table: #EDE9FE;     /* 浅紫 */
--chip-db:    #FFE4E6;     /* 浅粉 */
--chip-image: #CCFBF1;     /* 浅青 */
```

### 3.3 字体

```css
--font-body:    'Noto Serif SC', Georgia, serif;    /* 正文 */
--font-ui:      'Inter', -apple-system, sans-serif;  /* UI 元素 */
--font-mono:    'JetBrains Mono', monospace;          /* 代码/配置 */
```

### 3.4 组件风格

- **按钮**：圆角 6px，无边框，hover 时加深背景
- **输入框**：无边框，底部 1px 灰线，focus 时变蓝
- **面板**：白色背景，左侧 1px 边框，无阴影
- **Toast**：右下角浮出，3 秒自动消失，不阻断操作
- **芯片**：圆角 12px，浅色背景 + 深色文字，hover 时显示配置图标

### 3.5 动效

- 面板滑入/滑出：200ms ease-out
- 芯片 hover：100ms scale(1.02)
- 按钮点击：100ms opacity 0.8
- Toast 出现/消失：300ms fade

---

## 第 4 节：后端 API 简化

### 4.1 新端点设计

精简为 3 个资源 + 2 个工具：

```
资源（CRUD）:
  /api/templates          — 模板 CRUD
  /api/runs               — 运行记录（所有生成都走这里）
  /api/settings           — 全局设置（合并 profiles → 单一设置对象）

工具（无状态）:
  /api/analyze            — 导入 + AI 分析（合并 analyze + import-template）
  /api/compile            — 编译模板（检查配置完整性）
```

### 4.2 端点变更映射

| 现有端点 | 新设计 | 说明 |
|----------|--------|------|
| `POST /templates/analyze` | `POST /api/analyze` | 独立工具端点 |
| `POST /import-template` | 合并到 `POST /api/analyze` | 增加 file 参数支持文件上传 |
| `POST /templates/compile` | `POST /api/compile` | 独立工具端点 |
| `POST /generate` | 删除 | 统一走 /api/runs |
| `POST /batch` | 删除 | 一期不需要 |
| `GET/POST/PUT/DELETE /profiles` | `GET/PUT /api/settings` | 合并为单一设置对象 |
| `GET/POST/DELETE /runs` | 保持 | 增加 POST /runs/{id}/retry |
| `GET /fillers/schemas` | `GET /api/fillers/schemas` | 加 /api 前缀 |
| `GET /download/{path}` | `GET /api/download/{path}` | 加 /api 前缀 |

### 4.3 设置模型（替代 Profiles）

```json
// GET /api/settings
{
  "llm": {
    "endpoint": "http://localhost:8000/v1",
    "api_key": "sk-...",
    "model": "gpt-4"
  },
  "ragflow": {
    "endpoint": "http://localhost:9380",
    "api_key": "..."
  },
  "output": {
    "output_dir": "./reports",
    "font_name": "SimSun"
  },
  "mock_mode": false
}
```

不再需要创建/管理多个 profile 记录。一个设置对象，GET 读取，PUT 更新。

### 4.4 数据库迁移

- `config_profiles` 表 → 合并为 `settings` 表（单行，JSON 列）
- `generation_runs` 表不变
- `templates` 表不变

---

## 第 5 节：前端架构

### 5.1 组件拆分

```
src/
├── App.jsx                        # 路由 + 全局布局（<100 行）
├── pages/
│   └── EditorPage.jsx             # 主编辑器页面
├── components/
│   ├── editor/
│   │   ├── MarkdownEditor.jsx     # Monaco 编辑器包装
│   │   ├── EditorToolbar.jsx      # 顶部工具栏
│   │   └── PlaceholderChip.jsx    # inline 占位符芯片
│   ├── panels/
│   │   ├── FillingPanel.jsx       # 占位符配置侧滑面板
│   │   ├── TemplateSidebar.jsx    # 模板库侧边栏
│   │   ├── RunHistoryDrawer.jsx   # 运行记录抽屉
│   │   └── SettingsPanel.jsx      # 设置面板
│   ├── preview/
│   │   └── PreviewDock.jsx        # 底部预览
│   ├── import/
│   │   └── ImportDialog.jsx       # 导入对话框
│   └── common/
│       ├── Toast.jsx              # Toast 通知
│       ├── StatusBadge.jsx        # 运行状态
│       └── ErrorBoundary.jsx      # 错误边界
├── hooks/
│   ├── useTemplates.js            # 模板 CRUD
│   ├── useRuns.js                 # 运行管理
│   ├── useSettings.js             # 全局设置（替代 profiles）
│   ├── useAnalyze.js              # AI 分析
│   └── useEditor.js               # 编辑器状态
├── api/
│   └── client.js                  # API 客户端（简化版）
└── styles/
    └── tokens.css                 # 设计 token（颜色、字体、间距）
```

### 5.2 状态管理

用 React Context + useReducer：

```jsx
// WorkbenchContext 提供：
{
  template: { content, name, fillings, dirty },
  runs: { list, current },
  settings: { llm, ragflow, output, mock_mode },
  ui: { sidebar, panel, preview, toast }
}
```

### 5.3 移除的依赖

- `framer-motion` — 未使用，删除
- 用 CSS transitions 替代

### 5.4 关键交互流

**导入流**：ImportDialog → POST /api/analyze → 更新 editor content + fillings → 编辑器自动刷新

**配置流**：点击芯片 → FillingPanel 滑出 → 修改配置 → 写回 editor 的 report-agent 块 → 芯片颜色更新

**生成流**：点击 [生成] → POST /api/runs → 底部栏显示进度 → 完成 → 下载按钮

---

## 不在此次范围

- 深色主题（一期只做浅色）
- 国际化 i18n（一期只用中文）
- 移动端适配
- 批量生成 UI（后端 API 保留，前端暂不暴露）
- 实时协作

# Report Agent

单人报告生成工作台。导入或编写 Markdown 草稿后，可以直接在正文里处理 `{% placeholder %}`：默认以 chip 呈现，点击后弹出 popover 做高频配置，右侧保留完整 filler 面板，必要时切到源码模式查看原始 Markdown。底层始终保存 Markdown，`dry_run`、校验和生成链路不变。

## 你可以做什么

- 导入 Markdown / Word / 粘贴文本
- AI 自动分析并插入占位符
- chip 化编辑占位符，支持未配置、待校验、通过、错误状态
- 源码模式用于排错和高级编辑
- 右侧面板配置 filler、settings、运行历史
- 执行 `dry_run` 并生成 DOCX

## 启动

后端：

```bash
pip install -e ".[dev]"
report-agent serve --host 127.0.0.1 --port 8000 --reload
```

前端：

```bash
cd frontend
npm install
npm run dev
```

如果后端不在 `8000`，前端开发时改成：

```bash
VITE_API_PROXY_TARGET=http://127.0.0.1:8001 npm run dev
```

如果前端需要直接连别的 API 地址：

```bash
VITE_API_BASE_URL=http://127.0.0.1:8001 npm run dev
```

## 验证

```bash
pytest tests/ -v
cd frontend
npm run lint
node --test tests/*.test.js
npm run build
```

## 目录

- `src/report_agent/` 后端核心代码
- `frontend/src/` React 工作台
- `tests/` 后端测试
- `frontend/tests/` 前端 Node 测试
- `docs/plans/` 设计和实施计划

## 占位符约定

- 底层仍保存 `{% name %}`
- `fillings` 以占位符名为 key
- 复杂参数继续留在右侧完整面板
- 需要排错时切换到源码模式

## 配置

- 复制 `.env.example` 开始
- 不要提交真实密钥或内部地址

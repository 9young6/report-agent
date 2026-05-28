# Frontend Workbench

这是 Report Agent 的前端工作台，不是默认 Vite 模板页。

## 作用

前端围绕一个单人工作循环组织：

1. 导入 Markdown
2. 编辑模板
3. 配置 filler
4. 选择运行 profile
5. `dry_run`
6. 查看预览和步骤日志
7. 生成 DOCX

## 结构

- `src/App.jsx`: 当前工作台壳层
- `src/api/workbenchClient.js`: `/templates`、`/profiles`、`/runs` 客户端
- `src/workbench/state.js`: 运行请求构建和主状态规则
- `src/components/editor/`: 编辑器和工具栏
- `src/components/config/`: placeholder filler 配置面板
- `src/components/workbench/`: `PreviewDock`、`ProfileEditorForm`
- `src/config/runtime.js`: API base URL 和 dev proxy target

## 开发

```bash
npm install
npm run dev
```

默认代理目标：

- `/api` -> `http://localhost:8000`

如果后端不在 `8000`，通过环境变量覆盖：

```bash
VITE_API_PROXY_TARGET=http://127.0.0.1:8001 npm run dev
```

Windows PowerShell:

```powershell
$env:VITE_API_PROXY_TARGET='http://127.0.0.1:8001'
npm run dev
```

如果前端需要直接请求非代理 API，也可以覆盖：

```bash
VITE_API_BASE_URL=http://127.0.0.1:8001 npm run dev
```

## 质量检查

```bash
npm run lint
npm run build
node --test tests/*.test.js
```

## 当前设计约束

- 编辑器始终是主视觉中心
- 历史 run 不得覆盖当前 draft
- failed run 不得清空最近一次成功预览
- profile 选择采用按类型单选，最终提交 `profile_ids[]`
- `generate` 必须基于已保存模板资源

## 兼容说明

工作台已经不再使用旧的前端数据流：

- 旧 `useReportAgent`
- 旧侧栏导航壳层
- 旧独立预览面板

前端主路径现在统一走工作台资源接口和底部 `Preview Dock`。

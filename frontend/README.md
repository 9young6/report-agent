# Frontend Workbench

这里是 Report Agent 的前端工作台源码，不是一个需要独立部署的前端产品。

## 推荐启动方式

默认开发入口在仓库根目录：

```bash
report-agent dev
```

这个命令会同时启动：

- FastAPI 后端
- Vite 前端开发服务器

这样可以保持单应用开发体验，避免手动分别启动两次。

## 仅前端调试

只有在需要单独调试 Vite 行为时，才在当前目录执行：

```bash
npm install
npm run dev
```

默认代理：

- `/api` -> `http://127.0.0.1:8000`

如需覆盖代理目标：

```bash
VITE_API_PROXY_TARGET=http://127.0.0.1:8001 npm run dev
```

Windows PowerShell：

```powershell
$env:VITE_API_PROXY_TARGET = "http://127.0.0.1:8001"
npm run dev
```

如需显式指定 API 基地址，也可以使用：

```bash
VITE_API_BASE_URL=http://127.0.0.1:8001 npm run dev
```

## 构建与托管

前端构建命令：

```bash
npm run build
```

构建产物输出到 `frontend/dist`。在运行态，这个目录会由根应用的 `report-agent serve` 直接托管，用户通过同一个地址访问 UI 和 API。

## 质量检查

```bash
npm run lint
npm run build
node --test tests/*.test.js
```

## 目录概览

- `src/App.jsx`：工作台外壳
- `src/components/`：界面组件
- `src/hooks/`：复用 hooks
- `src/utils/`：工具函数
- `src/config/runtime.js`：运行时 API 地址解析

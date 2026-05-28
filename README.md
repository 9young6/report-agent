# Report Agent

Report Agent 是一个单用户、轻量级的报告生成工作台。项目只有一个应用：FastAPI 提供后端能力，前端在运行态由后端托管；开发态仍然使用 Vite，但默认入口统一为一个命令。

## 启动方式

先安装依赖：

```bash
pip install -e ".[dev]"
cd frontend
npm install
cd ..
```

开发模式使用 `report-agent dev`，它会同时启动后端和前端开发服务器：

```bash
report-agent dev
```

常用参数：

```bash
report-agent dev --api-host 127.0.0.1 --api-port 8000 --frontend-host 127.0.0.1 --frontend-port 5173
```

如果你更习惯脚本入口，也可以使用仓库根目录下的薄封装脚本：

```bash
./start_dev.sh
```

```powershell
.\start_dev.ps1
```

## 运行方式

运行态由后端直接托管前端构建产物，所以先构建前端：

```bash
cd frontend
npm run build
cd ..
```

构建结果会输出到 `frontend/dist`。之后使用 `report-agent serve` 启动单应用：

```bash
report-agent serve --host 127.0.0.1 --port 8000 --reload
```

对应脚本入口：

```bash
./start_server.sh --host 127.0.0.1 --port 8000 --reload
```

```powershell
.\start_server.ps1 --host 127.0.0.1 --port 8000 --reload
```

启动后：

- `/` 返回前端工作台
- `/api/*` 返回后端接口
- 前后端同源运行，不需要再手动分别启动两个产品

## 前端开发说明

前端仍然保留 Vite 作为开发工具，但默认不建议单独启动。日常开发优先使用根目录的 `report-agent dev`，这样 API 端口和前端代理配置会一起协调。

只有在单独调试前端时，才进入 `frontend/` 执行：

```bash
cd frontend
npm run dev
```

这时可通过 `VITE_API_PROXY_TARGET` 覆盖代理目标：

```bash
VITE_API_PROXY_TARGET=http://127.0.0.1:8001 npm run dev
```

Windows PowerShell：

```powershell
$env:VITE_API_PROXY_TARGET = "http://127.0.0.1:8001"
npm run dev
```

## 常用命令

生成示例报告：

```bash
report-agent generate -c examples/config.yaml -t examples/template.md -o report.docx
```

运行后端测试：

```bash
pytest tests/ -v
```

运行前端检查：

```bash
cd frontend
npm run lint
npm run build
node --test tests/*.test.js
```

## 目录说明

- `src/report_agent/`：后端核心代码
- `frontend/src/`：工作台前端源码
- `config/prompts/`：提示词模板
- `examples/`：示例模板与配置
- `reports/`：默认生成输出目录

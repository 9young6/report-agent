# Frontend Workbench

这是 Report Agent 的前端工作台。它默认用 chip 呈现正文里的占位符，点击 chip 可以直接改常用字段；源码模式保留给排错和高级编辑。

## 启动

```bash
npm install
npm run dev
```

如果后端不在 `8000`：

```bash
VITE_API_PROXY_TARGET=http://127.0.0.1:8001 npm run dev
```

如果需要直接指定 API 地址：

```bash
VITE_API_BASE_URL=http://127.0.0.1:8001 npm run dev
```

## 验证

```bash
npm run lint
npm run build
node --test tests/*.test.js
```

## 约定

- 文档默认优先 chip 视图
- 源码模式是显式开关
- 底层仍保存 Markdown，不改变后端占位符解析和生成链路

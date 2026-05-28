# Editor-Centric Frontend Redesign + Backend API Simplification

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Redesign the frontend from a three-column workbench to an editor-first single-page app (Craft/Typora style), and simplify the backend API by merging redundant endpoints.

**Architecture:** Frontend: single Monaco editor fills viewport, contextual panels slide in/out. State managed via React Context + useReducer. Backend: merge profiles into a single settings resource, move analysis tools out of /templates namespace, unify generation through /runs.

**Tech Stack:** React 19, Monaco Editor, Tailwind CSS v4, FastAPI, SQLite

---

## Phase 1: Backend API Simplification

### Task 1: Settings API (replace Profiles)

**Files:**
- Create: `src/report_agent/api/settings_router.py`
- Modify: `src/report_agent/core/workbench_store.py`
- Modify: `src/report_agent/api/server.py`
- Test: `tests/test_api_settings.py`

**Step 1: Add settings table to WorkbenchStore**

In `workbench_store.py`, add after the existing table creation (around line 85):

```python
conn.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value_json TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
""")
```

Add methods:

```python
def get_settings(self) -> dict[str, Any]:
    with self._connect() as conn:
        rows = conn.execute("SELECT key, value_json FROM settings").fetchall()
    result = {}
    for row in rows:
        result[row["key"]] = json.loads(row["value_json"])
    # Return structured defaults
    return {
        "llm": result.get("llm", {}),
        "ragflow": result.get("ragflow", {}),
        "output": result.get("output", {}),
        "mock_mode": result.get("mock_mode", False),
    }

def update_settings(self, settings: dict[str, Any]) -> dict[str, Any]:
    now = datetime.utcnow().isoformat() + "Z"
    with self._connect() as conn:
        for key, value in settings.items():
            conn.execute(
                "INSERT OR REPLACE INTO settings (key, value_json, updated_at) VALUES (?, ?, ?)",
                (key, json.dumps(value, ensure_ascii=False), now),
            )
    return self.get_settings()
```

**Step 2: Create settings router**

Create `src/report_agent/api/settings_router.py`:

```python
"""Settings API endpoints (replaces Profiles)."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from report_agent.core.workbench_store import WorkbenchStore
from report_agent.services.deps import get_workbench

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("")
async def get_settings(
    workbench: WorkbenchStore = Depends(get_workbench),
) -> dict[str, Any]:
    return workbench.get_settings()


@router.put("")
async def update_settings(
    payload: dict[str, Any],
    workbench: WorkbenchStore = Depends(get_workbench),
) -> dict[str, Any]:
    return workbench.update_settings(payload)
```

**Step 3: Write tests**

Create `tests/test_api_settings.py`:

```python
"""Tests for Settings API."""
from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from report_agent.api.server import app


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.mark.asyncio
async def test_get_settings_default(client):
    resp = await client.get("/api/settings")
    assert resp.status_code == 200
    data = resp.json()
    assert "llm" in data
    assert "ragflow" in data
    assert "output" in data
    assert data["mock_mode"] is False


@pytest.mark.asyncio
async def test_update_settings(client):
    payload = {
        "llm": {"endpoint": "http://localhost:8000/v1", "model": "gpt-4"},
        "mock_mode": True,
    }
    resp = await client.put("/api/settings", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["llm"]["model"] == "gpt-4"
    assert data["mock_mode"] is True

    # Verify persistence
    resp2 = await client.get("/api/settings")
    assert resp2.json()["llm"]["model"] == "gpt-4"
```

**Step 4: Run tests**

Run: `pytest tests/test_api_settings.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/report_agent/api/settings_router.py src/report_agent/core/workbench_store.py src/report_agent/api/server.py tests/test_api_settings.py
git commit -m "feat: add settings API to replace profiles"
```

---

### Task 2: Analyze + Compile tool endpoints

**Files:**
- Create: `src/report_agent/api/tools_router.py`
- Modify: `src/report_agent/api/server.py`
- Test: `tests/test_api.py`

**Step 1: Create tools router**

Create `src/report_agent/api/tools_router.py`:

```python
"""Stateless tool endpoints (analyze, compile)."""
from __future__ import annotations

import json
from typing import Any, Optional

from fastapi import APIRouter, File, Form, UploadFile
from pydantic import BaseModel, Field

from report_agent.core.template_compiler import TemplateCompiler
from report_agent.exceptions import ReportGenerationError
from report_agent.services.deps import get_compiler
from report_agent.services.template_service import (
    analyze_template_response,
    compile_template_response,
    decode_markdown_upload,
)

router = APIRouter(prefix="/api", tags=["tools"])


class AnalyzeRequest(BaseModel):
    template: str = Field(..., description="Markdown text to analyze")
    config: Optional[dict[str, Any]] = None


class CompileRequest(BaseModel):
    template: str = Field(..., description="Markdown template text")
    config: Optional[dict[str, Any]] = None


@router.post("/analyze")
async def analyze(req: AnalyzeRequest) -> dict[str, Any]:
    try:
        return await analyze_template_response(req.template, req.config)
    except ReportGenerationError as exc:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/analyze/upload")
async def analyze_upload(
    file: UploadFile = File(...),
    auto_analyze: bool = Form(default=True),
    config: Optional[str] = Form(default=None),
) -> dict[str, Any]:
    try:
        content = await file.read()
        markdown_text = decode_markdown_upload(content)
        if not auto_analyze:
            return {"template": markdown_text, "fillings": {}}
        cfg = json.loads(config) if config else {}
        return await analyze_template_response(markdown_text, cfg)
    except ReportGenerationError as exc:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/compile")
async def compile_template(req: CompileRequest) -> dict[str, Any]:
    try:
        return compile_template_response(req.template, req.config, compiler=get_compiler())
    except ReportGenerationError as exc:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail=str(exc)) from exc
```

**Step 2: Register router in server.py**

In `server.py`, add:

```python
from report_agent.api.tools_router import router as tools_router
app.include_router(tools_router)
```

**Step 3: Add tests for new endpoints**

Add to `tests/test_api.py`:

```python
@pytest.mark.asyncio
async def test_analyze_endpoint(client):
    payload = {
        "template": "# Report\n\nThis is a very long paragraph that should be detected as content to be generated by the AI because it is quite lengthy and detailed.\n",
        "config": {"mock_mode": True},
    }
    resp = await client.post("/api/analyze", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert "template" in data
    assert "fillings" in data


@pytest.mark.asyncio
async def test_compile_endpoint(client):
    payload = {
        "template": '{% summary type="llm" prompt="Write summary" %}\n',
    }
    resp = await client.post("/api/compile", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["compiled_template"].strip() == "{% summary %}"
```

**Step 4: Run tests**

Run: `pytest tests/test_api.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add src/report_agent/api/tools_router.py src/report_agent/api/server.py tests/test_api.py
git commit -m "feat: add /api/analyze and /api/compile tool endpoints"
```

---

### Task 3: Add retry endpoint for runs

**Files:**
- Modify: `src/report_agent/api/server.py`
- Modify: `src/report_agent/services/run_service.py`
- Test: `tests/test_api.py`

**Step 1: Add retry method to run_service**

In `run_service.py`, add:

```python
async def retry_run(
    workbench: WorkbenchStore,
    run_id: int,
) -> dict[str, Any]:
    """Re-execute a failed run using its stored snapshots."""
    original = workbench.get_run(run_id)
    if original.get("status") == "running":
        raise ReportGenerationError("Cannot retry a running job.")

    template_snapshot = original.get("template_snapshot") or {}
    profile_snapshot = original.get("profile_snapshot") or []
    input_params = original.get("input_params") or {}

    template_record = {
        "id": original.get("template_id"),
        "name": template_snapshot.get("name", "retry"),
        "markdown_source": template_snapshot.get("markdown_source", ""),
        "fillings": template_snapshot.get("fillings", {}),
        "example_params": template_snapshot.get("example_params", {}),
    }

    return await execute_run(
        workbench=workbench,
        template_record=template_record,
        profile_ids=[],
        input_params=input_params,
        mode=original.get("mode", "generate"),
        fallback_config={},
    )
```

**Step 2: Add endpoint**

In `server.py`, add:

```python
@app.post("/runs/{run_id}/retry")
async def retry_run(
    run_id: int,
    workbench: WorkbenchStore = Depends(get_workbench),
) -> JSONResponse:
    try:
        from report_agent.services.run_service import retry_run as do_retry
        result = await do_retry(workbench, run_id)
        status_code = 201 if result.get("status") == "succeeded" else 422
        return JSONResponse(status_code=status_code, content=result)
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
```

**Step 3: Commit**

```bash
git add src/report_agent/api/server.py src/report_agent/services/run_service.py
git commit -m "feat: add POST /runs/{id}/retry endpoint"
```

---

### Task 4: Clean up deprecated endpoints

**Files:**
- Modify: `src/report_agent/api/server.py`

**Step 1: Keep old endpoints but add deprecation headers**

For backward compatibility, keep the old endpoints but add deprecation warnings:

```python
# In generate endpoint, add header:
@app.post("/generate", response_model=GenerateResponse, deprecated=True)
```

Mark these as `deprecated=True` in the route decorator:
- `POST /generate`
- `POST /batch`
- `POST /templates/analyze`
- `POST /templates/compile`
- `POST /import-template`
- All `/profiles` endpoints

**Step 2: Commit**

```bash
git add src/report_agent/api/server.py
git commit -m "refactor: deprecate old endpoints in favor of /api/* namespace"
```

---

## Phase 2: Frontend Foundation

### Task 5: Design tokens + CSS overhaul

**Files:**
- Modify: `frontend/src/index.css`
- Create: `frontend/src/styles/tokens.css`

**Step 1: Create design tokens**

Create `frontend/src/styles/tokens.css`:

```css
:root {
  /* Colors */
  --bg: #FAFAF9;
  --surface: #FFFFFF;
  --surface-hover: #F5F5F4;
  --border: #E8E5E0;
  --border-subtle: #F0EDE8;
  --text: #1A1A1A;
  --text-secondary: #6B7280;
  --text-muted: #9CA3AF;
  --accent: #2563EB;
  --accent-hover: #1D4ED8;
  --accent-bg: rgba(37, 99, 235, 0.08);
  --success: #16A34A;
  --warning: #D97706;
  --error: #DC2626;

  /* Chip colors */
  --chip-llm: #DBEAFE;
  --chip-llm-text: #1E40AF;
  --chip-rag: #D1FAE5;
  --chip-rag-text: #065F46;
  --chip-calc: #FEF3C7;
  --chip-calc-text: #92400E;
  --chip-table: #EDE9FE;
  --chip-table-text: #5B21B6;
  --chip-db: #FFE4E6;
  --chip-db-text: #9F1239;
  --chip-image: #CCFBF1;
  --chip-image-text: #115E59;

  /* Typography */
  --font-body: 'Noto Serif SC', Georgia, serif;
  --font-ui: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  --font-mono: 'JetBrains Mono', 'SF Mono', monospace;

  /* Spacing */
  --editor-padding-x: 120px;
  --sidebar-width: 280px;
  --panel-width: 320px;
  --settings-width: 360px;

  /* Transitions */
  --transition-fast: 100ms ease;
  --transition-normal: 200ms ease-out;
  --transition-slow: 300ms ease;
}
```

**Step 2: Update index.css**

Replace `index.css` with new design tokens and base styles:

```css
@import "tailwindcss";
@import "./styles/tokens.css";

@layer base {
  body {
    background-color: var(--bg);
    color: var(--text);
    font-family: var(--font-ui);
    margin: 0;
    font-size: 15px;
    line-height: 1.6;
    -webkit-font-smoothing: antialiased;
  }

  * {
    border-color: var(--border);
  }
}

/* Scrollbar - subtle */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: #D6D3D1; border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: #A8A29E; }

/* Monaco placeholder styles */
.monaco-editor .placeholder-pill {
  font-family: var(--font-mono) !important;
  font-weight: 500 !important;
  font-size: 0.82em !important;
  border-bottom: 2px solid transparent !important;
  padding: 0 2px !important;
}

.monaco-editor .placeholder-pill-llm {
  color: var(--chip-llm-text) !important;
  border-bottom-color: var(--chip-llm-text) !important;
  background: var(--chip-llm) !important;
}
/* ... same pattern for rag, calc, table, db, image ... */

/* Preview prose */
.prose-report {
  font-family: var(--font-body);
  max-width: 680px;
  margin: 0 auto;
  padding: 2rem;
}
.prose-report h1, .prose-report h2, .prose-report h3 {
  font-family: var(--font-body);
  font-weight: 600;
}

/* Slide panel transitions */
.slide-panel {
  transition: transform var(--transition-normal);
}
.slide-panel-enter { transform: translateX(100%); }
.slide-panel-active { transform: translateX(0); }
```

**Step 3: Commit**

```bash
git add frontend/src/styles/tokens.css frontend/src/index.css
git commit -m "feat: add design tokens and overhaul CSS for editor-first layout"
```

---

### Task 6: New API client

**Files:**
- Create: `frontend/src/api/client.js`

**Step 1: Create simplified API client**

```javascript
import axios from 'axios';
import { resolveApiBaseUrl } from '../config/runtime.js';

const http = axios.create({
  baseURL: resolveApiBaseUrl(import.meta.env || {}),
  headers: { 'Content-Type': 'application/json' },
  timeout: 120000,
});

export const api = {
  // Templates
  listTemplates: () => http.get('/templates').then(r => r.data.templates || []),
  getTemplate: (id) => http.get(`/templates/${id}`).then(r => r.data),
  createTemplate: (payload) => http.post('/templates', payload).then(r => r.data),
  updateTemplate: (id, payload) => http.put(`/templates/${id}`, payload).then(r => r.data),
  deleteTemplate: (id) => http.delete(`/templates/${id}`).then(r => r.data),

  // Tools
  analyze: (template, config) => http.post('/api/analyze', { template, config }).then(r => r.data),
  analyzeUpload: (file, config) => {
    const fd = new FormData();
    fd.append('file', file);
    if (config) fd.append('config', JSON.stringify(config));
    return http.post('/api/analyze/upload', fd, { headers: { 'Content-Type': 'multipart/form-data' } }).then(r => r.data);
  },
  compile: (template, config) => http.post('/api/compile', { template, config }).then(r => r.data),

  // Settings
  getSettings: () => http.get('/api/settings').then(r => r.data),
  updateSettings: (settings) => http.put('/api/settings', settings).then(r => r.data),

  // Runs
  listRuns: () => http.get('/runs').then(r => r.data.runs || []),
  getRun: (id) => http.get(`/runs/${id}`).then(r => r.data),
  createRun: (payload) => http.post('/runs', payload).then(r => r.data),
  retryRun: (id) => http.post(`/runs/${id}/retry`).then(r => r.data),
  deleteRun: (id) => http.delete(`/runs/${id}`).then(r => r.data),

  // Fillers
  listFillerSchemas: () => http.get('/fillers/schemas').then(r => r.data),

  // Download
  downloadUrl: (path) => {
    const base = http.defaults.baseURL || '';
    return `${base}/download/${encodeURIComponent(path).replace(/%2F/g, '/')}`;
  },
};
```

**Step 2: Commit**

```bash
git add frontend/src/api/client.js
git commit -m "feat: create simplified API client for new endpoints"
```

---

### Task 7: WorkbenchContext + hooks

**Files:**
- Create: `frontend/src/context/WorkbenchContext.jsx`
- Create: `frontend/src/hooks/useTemplates.js`
- Create: `frontend/src/hooks/useRuns.js`
- Create: `frontend/src/hooks/useSettings.js`
- Create: `frontend/src/hooks/useAnalyze.js`

**Step 1: Create WorkbenchContext**

```jsx
import { createContext, useContext, useReducer, useCallback } from 'react';

const WorkbenchContext = createContext(null);

const initialState = {
  template: { content: '', name: 'Untitled', fillings: {}, dirty: false },
  runs: { list: [], current: null },
  settings: { llm: {}, ragflow: {}, output: {}, mock_mode: false },
  ui: { sidebar: false, panel: null, preview: false, toasts: [] },
};

function reducer(state, action) {
  switch (action.type) {
    case 'SET_TEMPLATE':
      return { ...state, template: { ...state.template, ...action.payload, dirty: true } };
    case 'SET_TEMPLATE_CLEAN':
      return { ...state, template: { ...state.template, dirty: false } };
    case 'SET_RUNS':
      return { ...state, runs: { ...state.runs, list: action.payload } };
    case 'SET_CURRENT_RUN':
      return { ...state, runs: { ...state.runs, current: action.payload } };
    case 'SET_SETTINGS':
      return { ...state, settings: action.payload };
    case 'TOGGLE_SIDEBAR':
      return { ...state, ui: { ...state.ui, sidebar: !state.ui.sidebar } };
    case 'SET_PANEL':
      return { ...state, ui: { ...state.ui, panel: action.payload } };
    case 'TOGGLE_PREVIEW':
      return { ...state, ui: { ...state.ui, preview: !state.ui.preview } };
    case 'ADD_TOAST':
      return { ...state, ui: { ...state.ui, toasts: [...state.ui.toasts, action.payload] } };
    case 'REMOVE_TOAST':
      return { ...state, ui: { ...state.ui, toasts: state.ui.toasts.filter(t => t.id !== action.payload) } };
    default:
      return state;
  }
}

export function WorkbenchProvider({ children }) {
  const [state, dispatch] = useReducer(reducer, initialState);
  return (
    <WorkbenchContext.Provider value={{ state, dispatch }}>
      {children}
    </WorkbenchContext.Provider>
  );
}

export function useWorkbench() {
  const ctx = useContext(WorkbenchContext);
  if (!ctx) throw new Error('useWorkbench must be used within WorkbenchProvider');
  return ctx;
}
```

**Step 2: Create hooks**

Create `useTemplates.js`:

```javascript
import { useCallback } from 'react';
import { api } from '../api/client';
import { useWorkbench } from '../context/WorkbenchContext';

export function useTemplates() {
  const { state, dispatch } = useWorkbench();

  const loadTemplate = useCallback(async (id) => {
    const record = await api.getTemplate(id);
    dispatch({
      type: 'SET_TEMPLATE',
      payload: {
        content: record.markdown_source,
        name: record.name,
        fillings: record.fillings || {},
        id: record.id,
      },
    });
    dispatch({ type: 'SET_TEMPLATE_CLEAN' });
  }, [dispatch]);

  const saveTemplate = useCallback(async () => {
    const { template } = state;
    const payload = {
      name: template.name,
      markdown_source: template.content,
      fillings: template.fillings,
    };
    if (template.id) {
      await api.updateTemplate(template.id, payload);
    } else {
      const created = await api.createTemplate(payload);
      dispatch({ type: 'SET_TEMPLATE', payload: { id: created.id } });
    }
    dispatch({ type: 'SET_TEMPLATE_CLEAN' });
  }, [state, dispatch]);

  return { loadTemplate, saveTemplate };
}
```

Create `useRuns.js`:

```javascript
import { useCallback, useState } from 'react';
import { api } from '../api/client';
import { useWorkbench } from '../context/WorkbenchContext';

export function useRuns() {
  const { state, dispatch } = useWorkbench();
  const [running, setRunning] = useState(false);

  const refreshRuns = useCallback(async () => {
    const runs = await api.listRuns();
    dispatch({ type: 'SET_RUNS', payload: runs });
  }, [dispatch]);

  const executeRun = useCallback(async (mode = 'dry_run') => {
    setRunning(true);
    try {
      const { template } = state;
      const result = await api.createRun({
        mode,
        template: {
          name: template.name,
          markdown_source: template.content,
          fillings: template.fillings,
        },
      });
      dispatch({ type: 'SET_CURRENT_RUN', payload: result });
      await refreshRuns();
      return result;
    } finally {
      setRunning(false);
    }
  }, [state, dispatch, refreshRuns]);

  return { runs: state.runs, running, executeRun, refreshRuns };
}
```

Create `useSettings.js`:

```javascript
import { useCallback, useEffect } from 'react';
import { api } from '../api/client';
import { useWorkbench } from '../context/WorkbenchContext';

export function useSettings() {
  const { state, dispatch } = useWorkbench();

  useEffect(() => {
    api.getSettings().then(s => dispatch({ type: 'SET_SETTINGS', payload: s }));
  }, [dispatch]);

  const updateSettings = useCallback(async (patch) => {
    const updated = await api.updateSettings(patch);
    dispatch({ type: 'SET_SETTINGS', payload: updated });
  }, [dispatch]);

  return { settings: state.settings, updateSettings };
}
```

Create `useAnalyze.js`:

```javascript
import { useCallback, useState } from 'react';
import { api } from '../api/client';
import { useWorkbench } from '../context/WorkbenchContext';

export function useAnalyze() {
  const { dispatch } = useWorkbench();
  const [analyzing, setAnalyzing] = useState(false);

  const analyze = useCallback(async (input, isFile = false) => {
    setAnalyzing(true);
    try {
      const result = isFile
        ? await api.analyzeUpload(input)
        : await api.analyze(input);
      dispatch({
        type: 'SET_TEMPLATE',
        payload: {
          content: result.template,
          fillings: result.fillings || {},
        },
      });
      return result;
    } finally {
      setAnalyzing(false);
    }
  }, [dispatch]);

  return { analyze, analyzing };
}
```

**Step 3: Commit**

```bash
git add frontend/src/context/ frontend/src/hooks/useTemplates.js frontend/src/hooks/useRuns.js frontend/src/hooks/useSettings.js frontend/src/hooks/useAnalyze.js
git commit -m "feat: add WorkbenchContext and core hooks for editor-first UI"
```

---

## Phase 3: Frontend Components

### Task 8: App shell + EditorPage

**Files:**
- Create: `frontend/src/App.jsx` (replace existing)
- Create: `frontend/src/pages/EditorPage.jsx`
- Modify: `frontend/src/main.jsx`

**Step 1: Create new App.jsx**

Replace `App.jsx` with a minimal shell:

```jsx
import { WorkbenchProvider } from './context/WorkbenchContext';
import EditorPage from './pages/EditorPage';
import ErrorBoundary from './components/common/ErrorBoundary';

export default function App() {
  return (
    <ErrorBoundary>
      <WorkbenchProvider>
        <EditorPage />
      </WorkbenchProvider>
    </ErrorBoundary>
  );
}
```

**Step 2: Create EditorPage.jsx**

This is the main layout shell:

```jsx
import { useWorkbench } from '../context/WorkbenchContext';
import Header from '../components/layout/Header';
import MarkdownEditor from '../components/editor/MarkdownEditor';
import EditorToolbar from '../components/editor/EditorToolbar';
import BottomBar from '../components/layout/BottomBar';
import TemplateSidebar from '../components/panels/TemplateSidebar';
import FillingPanel from '../components/panels/FillingPanel';
import SettingsPanel from '../components/panels/SettingsPanel';
import RunHistoryDrawer from '../components/panels/RunHistoryDrawer';
import PreviewDock from '../components/preview/PreviewDock';
import ImportDialog from '../components/import/ImportDialog';
import ToastContainer from '../components/common/ToastContainer';

export default function EditorPage() {
  const { state } = useWorkbench();
  const { ui } = state;

  return (
    <div className="h-screen flex flex-col" style={{ background: 'var(--bg)' }}>
      <Header />
      <div className="flex-1 flex overflow-hidden relative">
        {ui.sidebar && <TemplateSidebar />}
        <main className="flex-1 flex flex-col overflow-hidden">
          <EditorToolbar />
          <div className="flex-1 overflow-auto" style={{ padding: '0 var(--editor-padding-x)' }}>
            <MarkdownEditor />
          </div>
        </main>
        {ui.panel === 'filling' && <FillingPanel />}
        {ui.panel === 'settings' && <SettingsPanel />}
        {ui.panel === 'runs' && <RunHistoryDrawer />}
      </div>
      {ui.preview && <PreviewDock />}
      <BottomBar />
      <ToastContainer />
      {ui.importDialog && <ImportDialog />}
    </div>
  );
}
```

**Step 3: Commit**

```bash
git add frontend/src/App.jsx frontend/src/pages/EditorPage.jsx
git commit -m "feat: create app shell and EditorPage layout"
```

---

### Task 9: MarkdownEditor + PlaceholderChip

**Files:**
- Create: `frontend/src/components/editor/MarkdownEditor.jsx`
- Create: `frontend/src/components/editor/PlaceholderChip.jsx`

**Step 1: Create MarkdownEditor**

Wrap Monaco Editor with placeholder detection and click handling:

```jsx
import { useRef, useCallback } from 'react';
import Editor from '@monaco-editor/react';
import { useWorkbench } from '../../context/WorkbenchContext';

export default function MarkdownEditor() {
  const { state, dispatch } = useWorkbench();
  const editorRef = useRef(null);

  const handleChange = useCallback((value) => {
    dispatch({ type: 'SET_TEMPLATE', payload: { content: value || '' } });
  }, [dispatch]);

  const handleEditorMount = useCallback((editor) => {
    editorRef.current = editor;
    // Register click handler for placeholder detection
    editor.onMouseDown((e) => {
      const position = e.target.position;
      if (!position) return;
      const model = editor.getModel();
      if (!model) return;
      const line = model.getLineContent(position.lineNumber);
      // Detect if click is on a {% ... %} placeholder
      const regex = /\{%\s*(\w+)\s*%\}/g;
      let match;
      while ((match = regex.exec(line)) !== null) {
        const startCol = match.index + 1;
        const endCol = match.index + match[0].length + 1;
        if (position.column >= startCol && position.column <= endCol) {
          dispatch({ type: 'SET_PANEL', payload: 'filling' });
          // Store which placeholder was clicked
          dispatch({ type: 'SET_SELECTED_PLACEHOLDER', payload: match[1] });
          break;
        }
      }
    });
  }, [dispatch]);

  return (
    <div className="flex-1 min-h-0">
      <Editor
        height="100%"
        defaultLanguage="markdown"
        value={state.template.content}
        onChange={handleChange}
        onMount={handleEditorMount}
        options={{
          minimap: { enabled: false },
          lineNumbers: 'off',
          wordWrap: 'on',
          padding: { top: 40, bottom: 40 },
          fontSize: 16,
          lineHeight: 28,
          fontFamily: 'var(--font-body)',
          renderLineHighlight: 'none',
          overviewRulerLanes: 0,
          hideCursorInOverviewRuler: true,
          scrollbar: { vertical: 'auto', horizontal: 'hidden' },
        }}
        theme="light"
      />
    </div>
  );
}
```

**Step 2: Commit**

```bash
git add frontend/src/components/editor/MarkdownEditor.jsx
git commit -m "feat: create MarkdownEditor with placeholder click detection"
```

---

### Task 10: Layout components (Header, BottomBar)

**Files:**
- Create: `frontend/src/components/layout/Header.jsx`
- Create: `frontend/src/components/layout/BottomBar.jsx`

**Step 1: Create Header**

```jsx
import { Menu, Upload, History, Settings } from 'lucide-react';
import { useWorkbench } from '../../context/WorkbenchContext';

export default function Header() {
  const { dispatch } = useWorkbench();

  return (
    <header
      className="flex items-center justify-between px-4 h-12 border-b"
      style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}
    >
      <div className="flex items-center gap-3">
        <button
          onClick={() => dispatch({ type: 'TOGGLE_SIDEBAR' })}
          className="p-1.5 rounded hover:bg-gray-100"
          title="模板库"
        >
          <Menu size={18} />
        </button>
        <span className="text-sm font-medium" style={{ color: 'var(--text)' }}>
          Report Agent
        </span>
      </div>
      <div className="flex items-center gap-2">
        <button
          onClick={() => dispatch({ type: 'SET_PANEL', payload: 'import' })}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded text-sm"
          style={{ background: 'var(--accent)', color: '#fff' }}
        >
          <Upload size={14} />
          导入文件
        </button>
        <button
          onClick={() => dispatch({ type: 'SET_PANEL', payload: 'runs' })}
          className="p-1.5 rounded hover:bg-gray-100"
          title="运行记录"
        >
          <History size={18} />
        </button>
        <button
          onClick={() => dispatch({ type: 'SET_PANEL', payload: 'settings' })}
          className="p-1.5 rounded hover:bg-gray-100"
          title="设置"
        >
          <Settings size={18} />
        </button>
      </div>
    </header>
  );
}
```

**Step 2: Create BottomBar**

```jsx
import { Play, Download, Loader } from 'lucide-react';
import { useWorkbench } from '../../context/WorkbenchContext';
import { useRuns } from '../../hooks/useRuns';

export default function BottomBar() {
  const { state, dispatch } = useWorkbench();
  const { running, executeRun } = useRuns();
  const currentRun = state.runs.current;

  const handleDryRun = () => executeRun('dry_run');
  const handleGenerate = () => executeRun('generate');

  return (
    <div
      className="flex items-center justify-between px-4 h-10 border-t"
      style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}
    >
      <div className="flex items-center gap-2">
        <button
          onClick={handleDryRun}
          disabled={running}
          className="flex items-center gap-1.5 px-3 py-1 rounded text-xs"
          style={{ border: '1px solid var(--border)' }}
        >
          {running ? <Loader size={12} className="animate-spin" /> : <Play size={12} />}
          试运行
        </button>
        <button
          onClick={handleGenerate}
          disabled={running}
          className="flex items-center gap-1.5 px-3 py-1 rounded text-xs"
          style={{ background: 'var(--accent)', color: '#fff' }}
        >
          {running ? <Loader size={12} className="animate-spin" /> : <Download size={12} />}
          生成 DOCX
        </button>
      </div>
      <div className="flex items-center gap-3 text-xs" style={{ color: 'var(--text-muted)' }}>
        {currentRun?.status === 'succeeded' && currentRun?.output_relpath && (
          <a
            href={`/api/download/${encodeURIComponent(currentRun.output_relpath)}`}
            className="flex items-center gap-1"
            style={{ color: 'var(--accent)' }}
          >
            <Download size={12} /> 下载
          </a>
        )}
        {currentRun?.status === 'failed' && (
          <span style={{ color: 'var(--error)' }}>
            失败: {currentRun.error_summary?.slice(0, 50)}
          </span>
        )}
        {!currentRun && !running && <span>就绪</span>}
      </div>
    </div>
  );
}
```

**Step 3: Commit**

```bash
git add frontend/src/components/layout/
git commit -m "feat: create Header and BottomBar layout components"
```

---

### Task 11: FillingPanel + TemplateSidebar + SettingsPanel

**Files:**
- Create: `frontend/src/components/panels/FillingPanel.jsx`
- Create: `frontend/src/components/panels/TemplateSidebar.jsx`
- Create: `frontend/src/components/panels/SettingsPanel.jsx`

**Step 1: Create FillingPanel**

```jsx
import { X } from 'lucide-react';
import { useWorkbench } from '../../context/WorkbenchContext';

export default function FillingPanel() {
  const { state, dispatch } = useWorkbench();
  const selected = state.ui.selectedPlaceholder;
  const filling = state.template.fillings?.[selected] || {};

  const updateFilling = (key, value) => {
    dispatch({
      type: 'SET_TEMPLATE',
      payload: {
        fillings: {
          ...state.template.fillings,
          [selected]: { ...filling, [key]: value },
        },
      },
    });
  };

  return (
    <aside
      className="w-80 border-l h-full overflow-y-auto slide-panel"
      style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}
    >
      <div className="flex items-center justify-between p-4 border-b" style={{ borderColor: 'var(--border)' }}>
        <h3 className="text-sm font-medium">{selected || '占位符'}</h3>
        <button onClick={() => dispatch({ type: 'SET_PANEL', payload: null })}>
          <X size={16} />
        </button>
      </div>
      <div className="p-4 space-y-4">
        <div>
          <label className="text-xs" style={{ color: 'var(--text-secondary)' }}>类型</label>
          <select
            value={filling.type || 'llm'}
            onChange={(e) => updateFilling('type', e.target.value)}
            className="w-full mt-1 px-3 py-2 rounded text-sm border"
            style={{ borderColor: 'var(--border)' }}
          >
            <option value="llm">LLM</option>
            <option value="rag">RAG</option>
            <option value="calc">计算</option>
            <option value="table">表格</option>
            <option value="db">数据库</option>
            <option value="image">图表</option>
          </select>
        </div>
        {filling.type === 'llm' && (
          <>
            <div>
              <label className="text-xs" style={{ color: 'var(--text-secondary)' }}>Prompt</label>
              <textarea
                value={filling.prompt || ''}
                onChange={(e) => updateFilling('prompt', e.target.value)}
                rows={4}
                className="w-full mt-1 px-3 py-2 rounded text-sm border"
                style={{ borderColor: 'var(--border)', fontFamily: 'var(--font-mono)', fontSize: '13px' }}
              />
            </div>
            <div>
              <label className="text-xs" style={{ color: 'var(--text-secondary)' }}>System Prompt</label>
              <textarea
                value={filling.system_prompt || ''}
                onChange={(e) => updateFilling('system_prompt', e.target.value)}
                rows={2}
                className="w-full mt-1 px-3 py-2 rounded text-sm border"
                style={{ borderColor: 'var(--border)', fontFamily: 'var(--font-mono)', fontSize: '13px' }}
              />
            </div>
          </>
        )}
        {/* Add similar blocks for rag, calc, table, db, image types */}
      </div>
    </aside>
  );
}
```

**Step 2: Create TemplateSidebar**

```jsx
import { useState, useEffect } from 'react';
import { X, Plus, Search } from 'lucide-react';
import { api } from '../../api/client';
import { useWorkbench } from '../../context/WorkbenchContext';
import { useTemplates } from '../../hooks/useTemplates';

export default function TemplateSidebar() {
  const { dispatch } = useWorkbench();
  const { loadTemplate } = useTemplates();
  const [templates, setTemplates] = useState([]);
  const [search, setSearch] = useState('');

  useEffect(() => {
    api.listTemplates().then(setTemplates);
  }, []);

  const filtered = templates.filter(t =>
    t.name?.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <aside
      className="w-70 border-r h-full overflow-y-auto slide-panel"
      style={{ borderColor: 'var(--border)', background: 'var(--surface)', width: 'var(--sidebar-width)' }}
    >
      <div className="flex items-center justify-between p-3 border-b" style={{ borderColor: 'var(--border)' }}>
        <span className="text-sm font-medium">模板库</span>
        <button onClick={() => dispatch({ type: 'TOGGLE_SIDEBAR' })}>
          <X size={16} />
        </button>
      </div>
      <div className="p-2">
        <div className="relative">
          <Search size={14} className="absolute left-2 top-2.5" style={{ color: 'var(--text-muted)' }} />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="搜索模板..."
            className="w-full pl-8 pr-3 py-2 rounded text-sm border"
            style={{ borderColor: 'var(--border)' }}
          />
        </div>
      </div>
      <div className="p-2">
        <button
          onClick={() => dispatch({ type: 'SET_TEMPLATE', payload: { content: '', name: 'Untitled', id: null } })}
          className="w-full flex items-center gap-2 px-3 py-2 rounded text-sm hover:bg-gray-50"
        >
          <Plus size={14} /> 新建空白模板
        </button>
      </div>
      <div className="px-2">
        {filtered.map(t => (
          <button
            key={t.id}
            onClick={() => { loadTemplate(t.id); dispatch({ type: 'TOGGLE_SIDEBAR' }); }}
            className="w-full text-left px-3 py-2 rounded text-sm hover:bg-gray-50 mb-1"
          >
            <div className="font-medium truncate">{t.name}</div>
            <div className="text-xs" style={{ color: 'var(--text-muted)' }}>
              {t.updated_at?.slice(0, 10)}
            </div>
          </button>
        ))}
      </div>
    </aside>
  );
}
```

**Step 3: Create SettingsPanel**

```jsx
import { X } from 'lucide-react';
import { useWorkbench } from '../../context/WorkbenchContext';
import { useSettings } from '../../hooks/useSettings';

export default function SettingsPanel() {
  const { dispatch } = useWorkbench();
  const { settings, updateSettings } = useSettings();

  const update = (section, key, value) => {
    updateSettings({
      [section]: { ...settings[section], [key]: value },
    });
  };

  return (
    <aside
      className="border-l h-full overflow-y-auto slide-panel"
      style={{ borderColor: 'var(--border)', background: 'var(--surface)', width: 'var(--settings-width)' }}
    >
      <div className="flex items-center justify-between p-4 border-b" style={{ borderColor: 'var(--border)' }}>
        <h3 className="text-sm font-medium">设置</h3>
        <button onClick={() => dispatch({ type: 'SET_PANEL', payload: null })}>
          <X size={16} />
        </button>
      </div>
      <div className="p-4 space-y-6">
        <section>
          <h4 className="text-xs font-medium mb-3" style={{ color: 'var(--text-secondary)' }}>LLM</h4>
          <div className="space-y-3">
            <div>
              <label className="text-xs" style={{ color: 'var(--text-muted)' }}>Endpoint</label>
              <input
                value={settings.llm?.endpoint || ''}
                onChange={(e) => update('llm', 'endpoint', e.target.value)}
                className="w-full mt-1 px-3 py-1.5 rounded text-sm border"
                style={{ borderColor: 'var(--border)' }}
              />
            </div>
            <div>
              <label className="text-xs" style={{ color: 'var(--text-muted)' }}>Model</label>
              <input
                value={settings.llm?.model || ''}
                onChange={(e) => update('llm', 'model', e.target.value)}
                className="w-full mt-1 px-3 py-1.5 rounded text-sm border"
                style={{ borderColor: 'var(--border)' }}
              />
            </div>
          </div>
        </section>
        <section>
          <h4 className="text-xs font-medium mb-3" style={{ color: 'var(--text-secondary)' }}>模式</h4>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={settings.mock_mode || false}
              onChange={(e) => updateSettings({ mock_mode: e.target.checked })}
            />
            Mock 模式
          </label>
        </section>
      </div>
    </aside>
  );
}
```

**Step 4: Commit**

```bash
git add frontend/src/components/panels/
git commit -m "feat: create FillingPanel, TemplateSidebar, SettingsPanel"
```

---

### Task 12: ImportDialog + RunHistoryDrawer + PreviewDock

**Files:**
- Create: `frontend/src/components/import/ImportDialog.jsx`
- Create: `frontend/src/components/panels/RunHistoryDrawer.jsx`
- Modify: `frontend/src/components/workbench/PreviewDock.jsx`

**Step 1: Create ImportDialog**

```jsx
import { useRef, useState } from 'react';
import { X, FileText, Upload, Clipboard } from 'lucide-react';
import { useWorkbench } from '../../context/WorkbenchContext';
import { useAnalyze } from '../../hooks/useAnalyze';

export default function ImportDialog() {
  const { dispatch } = useWorkbench();
  const { analyze, analyzing } = useAnalyze();
  const fileRef = useRef(null);
  const [pasteText, setPasteText] = useState('');
  const [tab, setTab] = useState('file');

  const handleFile = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    await analyze(file, true);
    dispatch({ type: 'SET_PANEL', payload: null });
  };

  const handlePaste = async () => {
    if (!pasteText.trim()) return;
    await analyze(pasteText, false);
    dispatch({ type: 'SET_PANEL', payload: null });
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center" style={{ background: 'rgba(0,0,0,0.3)' }}>
      <div
        className="rounded-lg shadow-xl w-[480px]"
        style={{ background: 'var(--surface)' }}
      >
        <div className="flex items-center justify-between p-4 border-b" style={{ borderColor: 'var(--border)' }}>
          <h3 className="text-sm font-medium">导入文件</h3>
          <button onClick={() => dispatch({ type: 'SET_PANEL', payload: null })}>
            <X size={16} />
          </button>
        </div>
        <div className="flex border-b" style={{ borderColor: 'var(--border)' }}>
          <button
            onClick={() => setTab('file')}
            className={`flex-1 px-4 py-2 text-sm ${tab === 'file' ? 'border-b-2' : ''}`}
            style={tab === 'file' ? { borderColor: 'var(--accent)', color: 'var(--accent)' } : {}}
          >
            <FileText size={14} className="inline mr-1" /> 上传文件
          </button>
          <button
            onClick={() => setTab('paste')}
            className={`flex-1 px-4 py-2 text-sm ${tab === 'paste' ? 'border-b-2' : ''}`}
            style={tab === 'paste' ? { borderColor: 'var(--accent)', color: 'var(--accent)' } : {}}
          >
            <Clipboard size={14} className="inline mr-1" /> 粘贴文本
          </button>
        </div>
        <div className="p-4">
          {tab === 'file' ? (
            <div>
              <input ref={fileRef} type="file" accept=".md,.txt,.docx" onChange={handleFile} className="hidden" />
              <button
                onClick={() => fileRef.current?.click()}
                disabled={analyzing}
                className="w-full py-8 rounded border-2 border-dashed text-sm"
                style={{ borderColor: 'var(--border)', color: 'var(--text-muted)' }}
              >
                <Upload size={24} className="mx-auto mb-2" />
                {analyzing ? '分析中...' : '点击选择 .md / .txt / .docx 文件'}
              </button>
            </div>
          ) : (
            <div>
              <textarea
                value={pasteText}
                onChange={(e) => setPasteText(e.target.value)}
                rows={8}
                placeholder="粘贴 Markdown 文本..."
                className="w-full px-3 py-2 rounded text-sm border"
                style={{ borderColor: 'var(--border)', fontFamily: 'var(--font-mono)', fontSize: '13px' }}
              />
              <button
                onClick={handlePaste}
                disabled={analyzing || !pasteText.trim()}
                className="mt-3 w-full py-2 rounded text-sm"
                style={{ background: 'var(--accent)', color: '#fff' }}
              >
                {analyzing ? '分析中...' : '分析并导入'}
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
```

**Step 2: Create RunHistoryDrawer**

```jsx
import { useEffect } from 'react';
import { X, RotateCw, Trash2 } from 'lucide-react';
import { useWorkbench } from '../../context/WorkbenchContext';
import { useRuns } from '../../hooks/useRuns';

const STATUS_DOT = {
  running: 'bg-blue-400',
  succeeded: 'bg-green-500',
  failed: 'bg-red-500',
};

export default function RunHistoryDrawer() {
  const { dispatch } = useWorkbench();
  const { runs, refreshRuns } = useRuns();

  useEffect(() => { refreshRuns(); }, [refreshRuns]);

  return (
    <aside
      className="w-80 border-l h-full overflow-y-auto slide-panel"
      style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}
    >
      <div className="flex items-center justify-between p-4 border-b" style={{ borderColor: 'var(--border)' }}>
        <h3 className="text-sm font-medium">运行记录</h3>
        <button onClick={() => dispatch({ type: 'SET_PANEL', payload: null })}>
          <X size={16} />
        </button>
      </div>
      <div className="p-2">
        {(runs.list || []).map(run => (
          <div
            key={run.id}
            className="px-3 py-2 rounded hover:bg-gray-50 mb-1 cursor-pointer"
            onClick={() => dispatch({ type: 'SET_CURRENT_RUN', payload: run })}
          >
            <div className="flex items-center gap-2">
              <span className={`w-2 h-2 rounded-full ${STATUS_DOT[run.status] || 'bg-gray-300'}`} />
              <span className="text-sm font-medium truncate">{run.template_name || `Run #${run.id}`}</span>
            </div>
            <div className="text-xs mt-0.5" style={{ color: 'var(--text-muted)' }}>
              {run.mode} · {run.started_at?.slice(0, 16)}
            </div>
          </div>
        ))}
        {(!runs.list || runs.list.length === 0) && (
          <p className="text-sm text-center py-8" style={{ color: 'var(--text-muted)' }}>
            暂无运行记录
          </p>
        )}
      </div>
    </aside>
  );
}
```

**Step 3: Commit**

```bash
git add frontend/src/components/import/ frontend/src/components/panels/RunHistoryDrawer.jsx
git commit -m "feat: create ImportDialog, RunHistoryDrawer"
```

---

### Task 13: Toast + cleanup

**Files:**
- Create: `frontend/src/components/common/ToastContainer.jsx`
- Modify: `frontend/package.json` (remove framer-motion)

**Step 1: Create ToastContainer**

```jsx
import { useEffect } from 'react';
import { useWorkbench } from '../../context/WorkbenchContext';

export default function ToastContainer() {
  const { state, dispatch } = useWorkbench();

  useEffect(() => {
    if (state.ui.toasts.length === 0) return;
    const timer = setTimeout(() => {
      dispatch({ type: 'REMOVE_TOAST', payload: state.ui.toasts[0].id });
    }, 3000);
    return () => clearTimeout(timer);
  }, [state.ui.toasts, dispatch]);

  return (
    <div className="fixed bottom-14 right-4 z-50 space-y-2">
      {state.ui.toasts.map(toast => (
        <div
          key={toast.id}
          className="px-4 py-2 rounded shadow-lg text-sm"
          style={{
            background: toast.type === 'error' ? 'var(--error)' : 'var(--surface)',
            color: toast.type === 'error' ? '#fff' : 'var(--text)',
            border: toast.type !== 'error' ? '1px solid var(--border)' : 'none',
          }}
        >
          {toast.message}
        </div>
      ))}
    </div>
  );
}
```

**Step 2: Remove framer-motion**

```bash
cd frontend && npm uninstall framer-motion
```

**Step 3: Commit**

```bash
git add frontend/src/components/common/ToastContainer.jsx frontend/package.json frontend/package-lock.json
git commit -m "feat: add ToastContainer, remove unused framer-motion"
```

---

### Task 14: Wire everything + fix imports

**Files:**
- Modify: `frontend/src/main.jsx`
- Verify: all imports resolve

**Step 1: Update main.jsx**

```jsx
import './index.css';
import '@fontsource/jetbrains-mono';
import '@fontsource/noto-serif-sc';
import { createRoot } from 'react-dom/client';
import App from './App';

createRoot(document.getElementById('root')).render(<App />);
```

**Step 2: Run build to verify**

Run: `cd frontend && npm run build`
Expected: Build succeeds (may have warnings about unused imports from old code)

**Step 3: Run lint**

Run: `cd frontend && npm run lint`
Expected: No errors (warnings OK)

**Step 4: Commit**

```bash
git add frontend/src/main.jsx
git commit -m "feat: wire new frontend components together"
```

---

## Phase 4: Verification + Cleanup

### Task 15: Remove old components

**Files:**
- Delete: old `frontend/src/App.jsx` content (already replaced in Task 8)
- Delete: `frontend/src/workbench/state.js` (replaced by WorkbenchContext)
- Delete: `frontend/src/workbench/starter.js` (replaced by blank template in sidebar)
- Delete: `frontend/src/hooks/usePlaceholders.js` (replaced by FillingPanel)
- Delete: `frontend/src/hooks/useGlobalConfig.js` (replaced by useSettings)
- Delete: `frontend/src/hooks/useFillerSchemas.js` (inline in FillingPanel)
- Delete: `frontend/src/components/workbench/ProfileEditorForm.jsx` (profiles removed)
- Delete: `frontend/src/components/config/ConfigPanel.jsx` (replaced by FillingPanel)
- Delete: `frontend/src/components/config/DynamicForm.jsx` (replaced)
- Delete: `frontend/src/components/config/configPanelStyles.js` (replaced)
- Delete: `frontend/src/components/settings/SettingsPanel.jsx` (replaced by new SettingsPanel)
- Delete: `frontend/src/components/editor/Toolbar.jsx` (replaced by EditorToolbar)
- Delete: `frontend/src/utils/placeholderRegistry.js` (inline in components)
- Delete: `frontend/src/utils/authoring.js` (simplified, inline)
- Keep: `frontend/src/utils/parser.js` (still used)
- Keep: `frontend/src/api/workbenchClient.js` (keep for backward compat, new code uses client.js)
- Keep: `frontend/src/components/common/ErrorBoundary.jsx`

**Step 1: Delete old files**

```bash
rm frontend/src/workbench/state.js frontend/src/workbench/starter.js
rm frontend/src/hooks/usePlaceholders.js frontend/src/hooks/useGlobalConfig.js frontend/src/hooks/useFillerSchemas.js
rm frontend/src/components/workbench/ProfileEditorForm.jsx
rm frontend/src/components/config/ConfigPanel.jsx frontend/src/components/config/DynamicForm.jsx frontend/src/components/config/configPanelStyles.js
rm frontend/src/components/settings/SettingsPanel.jsx
rm frontend/src/components/editor/Toolbar.jsx
rm frontend/src/utils/placeholderRegistry.js frontend/src/utils/authoring.js
```

**Step 2: Verify build**

Run: `cd frontend && npm run build`
Expected: Build succeeds

**Step 3: Commit**

```bash
git add -A frontend/
git commit -m "refactor: remove old components replaced by editor-first redesign"
```

---

### Task 16: Full verification

**Step 1: Run backend tests**

Run: `pytest tests/ -v`
Expected: All PASS

**Step 2: Run frontend build**

Run: `cd frontend && npm run build`
Expected: Build succeeds

**Step 3: Manual smoke test**

Start backend: `report-agent serve --port 8000`
Start frontend: `cd frontend && npm run dev`
Open http://localhost:5173

Verify:
- Editor loads with empty state
- Import dialog works
- Settings panel opens
- Template sidebar opens
- Bottom bar shows run buttons

**Step 4: Final commit if needed**

```bash
git add -A
git commit -m "chore: final cleanup for editor-first redesign"
```

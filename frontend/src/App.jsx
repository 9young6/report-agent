import { useState, useCallback, useRef } from 'react';
import {
  Download,
  RefreshCw,
  PanelLeft,
  PanelRight,
  FileText,
  Settings,
  Upload,
  Save,
  Wand2,
  Trash2,
  AlertCircle,
} from 'lucide-react';
import MonacoEditor from './components/editor/MonacoEditor';
import Toolbar from './components/editor/Toolbar';
import PlaceholderNavigator from './components/sidebar/PlaceholderNavigator';
import PlaceholderPalette from './components/sidebar/PlaceholderPalette';
import ConfigPanel from './components/config/ConfigPanel';
import PreviewPanel from './components/preview/PreviewPanel';
import SettingsPanel from './components/settings/SettingsPanel';
import { usePlaceholders } from './hooks/usePlaceholders';
import { useReportAgent } from './hooks/useReportAgent';
import { useGlobalConfig } from './hooks/useGlobalConfig';
import {
  hasAuthoringBinding,
  removeAuthoringBlock,
  upsertAuthoringBlock,
} from './utils/authoring';

const DEFAULT_TEMPLATE = `# 月度报告

## 摘要

{% summary %}

## 数据明细

{% data_table %}

## 分析结论

{% conclusion %}
`;

function App() {
  const [template, setTemplate] = useState(DEFAULT_TEMPLATE);
  const [previewContent, setPreviewContent] = useState('');
  const [showNav, setShowNav] = useState(true);
  const [showConfig, setShowConfig] = useState(true);
  const [showPreview] = useState(true);
  const [showSettings, setShowSettings] = useState(false);
  const [showTemplates, setShowTemplates] = useState(false);
  const [savedTemplates, setSavedTemplates] = useState([]);
  const [toast, setToast] = useState(null);
  const editorRef = useRef(null);
  const fileInputRef = useRef(null);

  const showToast = useCallback((message, type = 'info') => {
    setToast({ message, type });
    setTimeout(() => setToast(null), 4000);
  }, []);

  const {
    fillings,
    activePlaceholder,
    setActivePlaceholder,
    syncPlaceholders,
    updateFilling,
  } = usePlaceholders();

  const globalConfig = useGlobalConfig();

  const {
    generate, loading, error,
    analyzeTemplate, importTemplate,
    saveTemplate, listTemplates, loadTemplate, deleteTemplate,
  } = useReportAgent(globalConfig.config);

  const handleTemplateChange = useCallback((value) => {
    setTemplate(value);
    syncPlaceholders(value);
  }, [syncPlaceholders]);

  const handleInsertPlaceholder = useCallback((name) => {
    if (editorRef.current) {
      const editor = editorRef.current;
      const selection = editor.getSelection();
      const text = `{% ${name} %}`;
      editor.executeEdits('toolbar', [
        {
          range: selection,
          text,
          forceMoveMarkers: true,
        },
      ]);
      editor.focus();
    }
  }, []);

  const handleFormat = useCallback((format) => {
    if (!editorRef.current) return;
    const editor = editorRef.current;
    const selection = editor.getSelection();

    const formatMap = {
      bold: '****',
      h1: '# ',
      h2: '## ',
      list: '- ',
    };

    if (format === 'bold') {
      const selectedText = editor.getModel().getValueInRange(selection);
      editor.executeEdits('format', [
        {
          range: selection,
          text: selectedText ? `**${selectedText}**` : '****',
          forceMoveMarkers: true,
        },
      ]);
    } else {
      const pos = selection.getStartPosition();
      editor.executeEdits('format', [
        {
          range: {
            startLineNumber: pos.lineNumber,
            startColumn: 1,
            endLineNumber: pos.lineNumber,
            endColumn: 1,
          },
          text: formatMap[format],
          forceMoveMarkers: true,
        },
      ]);
    }
    editor.focus();
  }, []);

  const handlePreview = useCallback(async () => {
    try {
      const data = await generate(template, fillings, true);
      setPreviewContent(data.rendered);
    } catch {
      setPreviewContent('');
    }
  }, [generate, template, fillings]);

  const handleGenerate = useCallback(async () => {
    try {
      const data = await generate(template, fillings, false);
      setPreviewContent(data.rendered);
      showToast('报告已生成: ' + data.output_path);
    } catch (err) {
      showToast(err.message || '生成失败', 'error');
    }
  }, [generate, template, fillings, showToast]);

  const handleImportFile = useCallback(async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const data = await importTemplate(file, true);
      setTemplate(data.template);
      syncPlaceholders(data.template);
      // Merge auto-generated fillings into existing state
      Object.entries(data.fillings || {}).forEach(([name, cfg]) => {
        updateFilling(name, cfg);
      });
      showToast(`已导入并分析: 发现 ${Object.keys(data.fillings || {}).length} 个占位符`);
    } catch (err) {
      showToast(err.message || '导入失败', 'error');
    }
    e.target.value = '';
  }, [importTemplate, syncPlaceholders, updateFilling, showToast]);

  const handleAnalyze = useCallback(async () => {
    try {
      const data = await analyzeTemplate(template);
      setTemplate(data.template);
      syncPlaceholders(data.template);
      Object.entries(data.fillings || {}).forEach(([name, cfg]) => {
        updateFilling(name, cfg);
      });
      showToast(`智能分析完成: 发现 ${Object.keys(data.fillings || {}).length} 个占位符`);
    } catch (err) {
      showToast(err.message || '分析失败', 'error');
    }
  }, [analyzeTemplate, template, syncPlaceholders, updateFilling, showToast]);

  const handleSaveTemplate = useCallback(async () => {
    try {
      await saveTemplate(template, fillings);
      showToast('模板已保存');
      const list = await listTemplates();
      setSavedTemplates(list);
    } catch (err) {
      showToast(err.message || '保存失败', 'error');
    }
  }, [saveTemplate, template, fillings, listTemplates, showToast]);

  const handleLoadTemplateList = useCallback(async () => {
    const list = await listTemplates();
    setSavedTemplates(list);
    setShowTemplates(!showTemplates);
  }, [listTemplates, showTemplates]);

  const handleLoadTemplate = useCallback(async (filename) => {
    try {
      const data = await loadTemplate(filename);
      setTemplate(data.template);
      syncPlaceholders(data.template);
      Object.entries(data.fillings || {}).forEach(([name, cfg]) => {
        updateFilling(name, cfg);
      });
      setShowTemplates(false);
      showToast('模板已加载');
    } catch (err) {
      showToast(err.message || '加载失败', 'error');
    }
  }, [loadTemplate, syncPlaceholders, updateFilling, showToast]);

  const handleDeleteTemplate = useCallback(async (filename, e) => {
    e.stopPropagation();
    if (!window.confirm('确定删除此模板?')) return;
    try {
      await deleteTemplate(filename);
      setSavedTemplates((prev) => prev.filter((t) => t.filename !== filename));
      showToast('模板已删除');
    } catch {
      showToast('删除失败', 'error');
    }
  }, [deleteTemplate, showToast]);

  const handlePlaceholderClick = useCallback((name) => {
    setActivePlaceholder(name);
    setShowConfig(true);
  }, [setActivePlaceholder]);

  const handleConfigUpdate = useCallback((name, updates) => {
    const nextType = updates.type || fillings[name]?.type || 'llm';
    const authoringBacked = hasAuthoringBinding(template, name);
    const isAuthoringType = nextType === 'llm' || nextType === 'rag';

    if (isAuthoringType) {
      const nextTemplate = upsertAuthoringBlock(template, name, {
        ...(fillings[name] || {}),
        ...updates,
        type: nextType,
      });
      setTemplate(nextTemplate);
      syncPlaceholders(nextTemplate);
      return;
    }

    if (authoringBacked) {
      const nextTemplate = removeAuthoringBlock(template, name);
      setTemplate(nextTemplate);
      syncPlaceholders(nextTemplate);
    }

    updateFilling(name, updates);
  }, [fillings, syncPlaceholders, template, updateFilling]);

  const handleEditorMount = useCallback((editor) => {
    editorRef.current = editor;
  }, []);

  return (
    <div className="h-screen flex flex-col" style={{ backgroundColor: '#0C0C0E', color: '#E8E6E1' }}>
      {/* Header */}
      <header
        className="flex items-center justify-between px-4 py-2 shrink-0"
        style={{ backgroundColor: '#141416', borderBottom: '1px solid #2A2A2E' }}
      >
        <div className="flex items-center gap-3">
          <FileText size={18} style={{ color: '#D4A843' }} />
          <h1
            className="text-base font-semibold tracking-tight"
            style={{ fontFamily: "'Playfair Display', 'Noto Serif SC', Georgia, serif" }}
          >
            Report Agent
          </h1>
          <span
            className="text-[11px] tracking-widest uppercase ml-2"
            style={{ color: '#4A4A4E', fontFamily: "'JetBrains Mono', monospace" }}
          >
            Editor
          </span>
        </div>
        <div className="flex items-center gap-1">
          <button
            onClick={() => setShowNav(!showNav)}
            className="p-1.5 transition-colors"
            style={{
              backgroundColor: showNav ? '#1A1A1D' : 'transparent',
              color: showNav ? '#E8E6E1' : '#6B6B70',
            }}
            onMouseEnter={(e) => {
              if (!showNav) e.currentTarget.style.color = '#E8E6E1';
            }}
            onMouseLeave={(e) => {
              if (!showNav) e.currentTarget.style.color = '#6B6B70';
            }}
            title="切换导航"
          >
            <PanelLeft size={16} />
          </button>
          <button
            onClick={() => setShowConfig(!showConfig)}
            className="p-1.5 transition-colors"
            style={{
              backgroundColor: showConfig ? '#1A1A1D' : 'transparent',
              color: showConfig ? '#E8E6E1' : '#6B6B70',
            }}
            onMouseEnter={(e) => {
              if (!showConfig) e.currentTarget.style.color = '#E8E6E1';
            }}
            onMouseLeave={(e) => {
              if (!showConfig) e.currentTarget.style.color = '#6B6B70';
            }}
            title="切换配置面板"
          >
            <PanelRight size={16} />
          </button>
          <button
            onClick={() => setShowSettings(!showSettings)}
            className="p-1.5 transition-colors"
            style={{
              backgroundColor: showSettings ? '#1A1A1D' : 'transparent',
              color: showSettings ? '#E8E6E1' : '#6B6B70',
            }}
            onMouseEnter={(e) => {
              if (!showSettings) e.currentTarget.style.color = '#E8E6E1';
            }}
            onMouseLeave={(e) => {
              if (!showSettings) e.currentTarget.style.color = '#6B6B70';
            }}
            title="全局设置"
          >
            <Settings size={16} />
          </button>
          <div className="w-px h-5 mx-2" style={{ backgroundColor: '#2A2A2E' }} />
          <input
            ref={fileInputRef}
            type="file"
            accept=".md,.markdown,.txt"
            onChange={handleImportFile}
            className="hidden"
          />
          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={loading}
            className="flex items-center gap-1.5 px-3 py-1.5 text-sm transition-colors disabled:opacity-40"
            style={{
              backgroundColor: 'transparent',
              color: '#6B6B70',
              border: '1px solid transparent',
              fontFamily: "'JetBrains Mono', monospace",
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.color = '#E8E6E1';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.color = '#6B6B70';
            }}
            title="导入 Markdown 文件"
          >
            <Upload size={13} />
            导入
          </button>
          <button
            onClick={handleAnalyze}
            disabled={loading}
            className="flex items-center gap-1.5 px-3 py-1.5 text-sm transition-colors disabled:opacity-40"
            style={{
              backgroundColor: 'transparent',
              color: '#6B6B70',
              border: '1px solid transparent',
              fontFamily: "'JetBrains Mono', monospace",
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.color = '#B794F6';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.color = '#6B6B70';
            }}
            title="智能分析并自动插入占位符"
          >
            <Wand2 size={13} />
            智能分析
          </button>
          <button
            onClick={handleSaveTemplate}
            disabled={loading}
            className="flex items-center gap-1.5 px-3 py-1.5 text-sm transition-colors disabled:opacity-40"
            style={{
              backgroundColor: 'transparent',
              color: '#6B6B70',
              border: '1px solid transparent',
              fontFamily: "'JetBrains Mono', monospace",
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.color = '#E8E6E1';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.color = '#6B6B70';
            }}
            title="保存当前模板和配置"
          >
            <Save size={13} />
            保存
          </button>
          <button
            onClick={handleLoadTemplateList}
            disabled={loading}
            className="flex items-center gap-1.5 px-3 py-1.5 text-sm transition-colors disabled:opacity-40"
            style={{
              backgroundColor: showTemplates ? '#1A1A1D' : 'transparent',
              color: showTemplates ? '#E8E6E1' : '#6B6B70',
              border: '1px solid transparent',
              fontFamily: "'JetBrains Mono', monospace",
            }}
            onMouseEnter={(e) => {
              if (!showTemplates) e.currentTarget.style.color = '#E8E6E1';
            }}
            onMouseLeave={(e) => {
              if (!showTemplates) e.currentTarget.style.color = '#6B6B70';
            }}
            title="加载已保存的模板"
          >
            <FileText size={13} />
            模板库
          </button>
          <div className="w-px h-5 mx-2" style={{ backgroundColor: '#2A2A2E' }} />
          <button
            onClick={handlePreview}
            disabled={loading}
            className="flex items-center gap-1.5 px-3 py-1.5 text-sm transition-colors disabled:opacity-40"
            style={{
              backgroundColor: '#1A1A1D',
              color: '#E8E6E1',
              border: '1px solid #2A2A2E',
              fontFamily: "'JetBrains Mono', monospace",
            }}
            onMouseEnter={(e) => {
              if (!loading) {
                e.currentTarget.style.borderColor = '#D4A843';
                e.currentTarget.style.color = '#D4A843';
              }
            }}
            onMouseLeave={(e) => {
              if (!loading) {
                e.currentTarget.style.borderColor = '#2A2A2E';
                e.currentTarget.style.color = '#E8E6E1';
              }
            }}
          >
            <RefreshCw size={13} className={loading ? 'animate-spin' : ''} />
            预览
          </button>
          <button
            onClick={handleGenerate}
            disabled={loading}
            className="flex items-center gap-1.5 px-3 py-1.5 text-sm transition-colors disabled:opacity-40"
            style={{
              backgroundColor: '#D4A843',
              color: '#0C0C0E',
              fontFamily: "'JetBrains Mono', monospace",
              fontWeight: 500,
            }}
            onMouseEnter={(e) => {
              if (!loading) e.currentTarget.style.backgroundColor = '#E5B84A';
            }}
            onMouseLeave={(e) => {
              if (!loading) e.currentTarget.style.backgroundColor = '#D4A843';
            }}
          >
            <Download size={13} />
            生成 DOCX
          </button>
        </div>
      </header>

      {/* Toast */}
      {toast && (
        <div
          className="flex items-center gap-2 px-4 py-2 shrink-0"
          style={{
            backgroundColor: toast.type === 'error' ? '#2A1515' : '#1A1A1D',
            borderBottom: '1px solid #2A2A2E',
            color: toast.type === 'error' ? '#FB7185' : '#E8E6E1',
            fontFamily: "'JetBrains Mono', monospace",
            fontSize: '12px',
          }}
        >
          <AlertCircle size={13} />
          {toast.message}
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex overflow-hidden">
        {/* Left Sidebar */}
        {showNav && (
          <div
            className="w-56 flex flex-col shrink-0"
            style={{ borderRight: '1px solid #2A2A2E', backgroundColor: '#141416' }}
          >
            {showTemplates && (
              <div className="flex-1 overflow-auto" style={{ borderBottom: '1px solid #2A2A2E' }}>
                <div className="px-3 py-2 text-[10px] tracking-widest uppercase" style={{ color: '#6B6B70', fontFamily: "'JetBrains Mono', monospace" }}>
                  已保存模板
                </div>
                {savedTemplates.length === 0 && (
                  <div className="px-3 py-2 text-xs" style={{ color: '#4A4A4E' }}>暂无保存的模板</div>
                )}
                {savedTemplates.map((t) => (
                  <div
                    key={t.filename}
                    className="px-3 py-2 cursor-pointer transition-colors group flex items-center justify-between"
                    style={{ borderBottom: '1px solid #1A1A1D' }}
                    onClick={() => handleLoadTemplate(t.filename)}
                    onMouseEnter={(e) => { e.currentTarget.style.backgroundColor = '#1A1A1D'; }}
                    onMouseLeave={(e) => { e.currentTarget.style.backgroundColor = 'transparent'; }}
                  >
                    <div className="flex-1 min-w-0">
                      <div className="text-xs truncate" style={{ color: '#E8E6E1' }}>{t.title}</div>
                      <div className="text-[10px] mt-0.5" style={{ color: '#4A4A4E' }}>
                        {t.placeholder_count} 占位符 · {t.saved_at?.slice(0, 10)}
                      </div>
                    </div>
                    <button
                      onClick={(e) => handleDeleteTemplate(t.filename, e)}
                      className="p-1 opacity-0 group-hover:opacity-100 transition-opacity"
                      style={{ color: '#6B6B70' }}
                      onMouseEnter={(e) => { e.currentTarget.style.color = '#FB7185'; }}
                      onMouseLeave={(e) => { e.currentTarget.style.color = '#6B6B70'; }}
                      title="删除"
                    >
                      <Trash2 size={12} />
                    </button>
                  </div>
                ))}
              </div>
            )}
            {!showTemplates && (
              <>
                <PlaceholderNavigator
                  template={template}
                  fillings={fillings}
                  activePlaceholder={activePlaceholder}
                  onSelect={(name) => {
                    setActivePlaceholder(name);
                    setShowConfig(true);
                  }}
                />
                <div className="flex-1" style={{ borderTop: '1px solid #2A2A2E' }}>
                  <PlaceholderPalette onInsert={handleInsertPlaceholder} />
                </div>
              </>
            )}
          </div>
        )}

        {/* Editor */}
        <div className="flex-1 flex flex-col min-w-0" style={{ borderRight: '1px solid #2A2A2E' }}>
          <Toolbar onInsertPlaceholder={handleInsertPlaceholder} onFormat={handleFormat} />
          <div className="flex-1">
            <MonacoEditor
              value={template}
              onChange={handleTemplateChange}
              fillings={fillings}
              onPlaceholderClick={handlePlaceholderClick}
              onMount={handleEditorMount}
            />
          </div>
        </div>

        {/* Right Panels */}
        <div className="flex shrink-0">
          {/* Config Panel */}
          {showConfig && !showSettings && (
            <div
              className="w-80 flex flex-col"
              style={{ borderRight: '1px solid #2A2A2E', backgroundColor: '#141416' }}
            >
              <ConfigPanel
                placeholder={activePlaceholder}
                fillings={fillings}
                onUpdate={handleConfigUpdate}
                onClose={() => setActivePlaceholder(null)}
              />
            </div>
          )}

          {/* Settings Panel */}
          {showSettings && (
            <div
              className="w-80 flex flex-col"
              style={{ borderRight: '1px solid #2A2A2E', backgroundColor: '#141416' }}
            >
              <SettingsPanel
                config={globalConfig.config}
                onUpdateServices={globalConfig.updateServices}
                onUpdateMode={globalConfig.updateMode}
                onUpdateOutput={globalConfig.updateOutput}
                onReset={globalConfig.resetConfig}
                onClose={() => setShowSettings(false)}
              />
            </div>
          )}

          {/* Preview */}
          {showPreview && (
            <div className="w-96 flex flex-col" style={{ backgroundColor: '#141416' }}>
              <PreviewPanel content={previewContent} loading={loading} error={error} />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default App;

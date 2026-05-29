import { useEffect, useMemo, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import {
  CheckCircle2,
  FileDown,
  FolderOpen,
  PanelLeft,
  Play,
  ScanSearch,
  Settings2,
  Sparkles,
  TriangleAlert,
  XCircle,
} from 'lucide-react';

import MarkdownEditor from '../editor/MarkdownEditor';
import TemplateSidebar from '../panels/TemplateSidebar';
import ImportDialog from '../import/ImportDialog';
import ToastContainer from '../common/ToastContainer';
import { useWorkbench } from '../../hooks/useWorkbench';
import { useTemplates } from '../../hooks/useTemplates';
import { useSettings } from '../../hooks/useSettings';
import { useRuns } from '../../hooks/useRuns';
import { useAnalyze } from '../../hooks/useAnalyze';
import { api } from '../../api/client';
import {
  applyAllSuggestions,
  applySuggestion,
  derivePlaceholderItems,
  derivePreviewSource,
} from '../../utils/workbenchDerived.js';

const STATUS_META = {
  unconfigured: { label: '未配置', tone: 'var(--text-muted)' },
  pending: { label: '待验证', tone: 'var(--warning)' },
  error: { label: '错误', tone: 'var(--error)' },
  passed: { label: '已通过', tone: 'var(--success)' },
};

function toErrorMessage(error) {
  return error?.response?.data?.detail || error?.message || '未知错误';
}

function mapSchemas(items = []) {
  return new Map(items.map((schema) => [schema.type, schema]));
}

export default function SingleScreenWorkbench() {
  const { state, dispatch, addToast } = useWorkbench();
  const { saveTemplate, newTemplate, refreshTemplates } = useTemplates();
  const { settings, updateSettings } = useSettings();
  const { runs, running, refreshRuns, executeDraftRun, executeGenerateRun } = useRuns();
  const { analyzeSuggestions, analyzing } = useAnalyze();
  const [schemaLoading, setSchemaLoading] = useState(false);
  const [placeholderFilter, setPlaceholderFilter] = useState('all');
  const [resultTab, setResultTab] = useState('preview');
  const [checking, setChecking] = useState(false);

  useEffect(() => {
    refreshRuns();
    refreshTemplates();
  }, [refreshRuns, refreshTemplates]);

  useEffect(() => {
    let cancelled = false;
    async function loadSchemas() {
      setSchemaLoading(true);
      try {
        const result = await api.listFillerSchemas();
        if (!cancelled) {
          dispatch({ type: 'SET_SCHEMAS', payload: result.schemas || [] });
        }
      } catch (error) {
        console.error('Failed to load filler schemas:', error);
      } finally {
        if (!cancelled) {
          setSchemaLoading(false);
        }
      }
    }
    loadSchemas();
    return () => {
      cancelled = true;
    };
  }, [dispatch]);

  const schemaMap = useMemo(() => mapSchemas(state.schemas), [state.schemas]);
  const placeholderItems = useMemo(() => derivePlaceholderItems({
    markdown: state.template.content,
    fillings: state.template.fillings,
    validationResult: state.ui.validationResult,
    compiledBindings: state.ui.validationResult?.bindings || {},
  }), [state.template.content, state.template.fillings, state.ui.validationResult]);

  const filteredPlaceholderItems = useMemo(() => {
    if (placeholderFilter === 'all') return placeholderItems;
    return placeholderItems.filter((item) => item.status === placeholderFilter);
  }, [placeholderFilter, placeholderItems]);

  const preview = derivePreviewSource({
    markdown: state.template.content,
    currentRun: runs.current,
    templateId: state.template.id,
    dirty: state.template.dirty,
  });

  useEffect(() => {
    dispatch({ type: 'SET_PREVIEW_SOURCE', payload: preview.mode });
  }, [dispatch, preview.mode]);

  const runPreparation = useMemo(() => {
    const llmReady = Boolean(settings.mock_mode || settings.llm?.model || settings.llm?.endpoint);
    const ragReady = Boolean(settings.mock_mode || (settings.ragflow?.endpoint && settings.ragflow?.api_key));
    const outputReady = Boolean(settings.output?.output_dir);
    return [
      { key: 'llm', label: 'LLM', ready: llmReady, detail: settings.mock_mode ? 'Mock 模式' : (settings.llm?.model || '未设置') },
      { key: 'rag', label: 'RAGFlow', ready: ragReady, detail: settings.mock_mode ? 'Mock 模式' : (settings.ragflow?.endpoint || '未设置') },
      { key: 'output', label: '输出目录', ready: outputReady, detail: settings.output?.output_dir || '未设置' },
      { key: 'mock', label: 'Mock 模式', ready: true, detail: settings.mock_mode ? '已开启' : '关闭' },
    ];
  }, [settings]);

  const validationChecks = state.ui.validationResult?.checks || [];
  const activeSuggestions = (state.ui.aiSuggestions || []).filter(
    (item) => !state.ui.ignoredSuggestionIds.includes(item.id),
  );

  function updateTemplateFillings(nextFillings) {
    dispatch({ type: 'SET_TEMPLATE', payload: { fillings: nextFillings } });
  }

  function updatePlaceholder(name, patch) {
    updateTemplateFillings({
      ...state.template.fillings,
      [name]: {
        ...(state.template.fillings[name] || {}),
        ...patch,
      },
    });
  }

  function handleQuickPlaceholderEdit(name, fieldName, value) {
    updatePlaceholder(name, { [fieldName]: value });
  }

  function handleOpenFullPlaceholderConfig(name) {
    dispatch({ type: 'SET_SELECTED_PLACEHOLDER', payload: name });
    dispatch({ type: 'SET_SELECTED_PLACEHOLDER_RANGE', payload: null });
    dispatch({ type: 'SET_INSPECTOR_TAB', payload: 'placeholders' });
  }

  function updateFieldValue(name, field, rawValue) {
    let value = rawValue;
    if (field.type === 'number') {
      value = rawValue === '' ? '' : Number(rawValue);
    } else if (field.type === 'boolean') {
      value = Boolean(rawValue);
    } else if (field.type === 'list') {
      value = String(rawValue).split(',').map((item) => item.trim()).filter(Boolean);
    }
    updatePlaceholder(name, { [field.name]: value });
  }

  async function runValidation(mode = 'dry_run') {
    setChecking(true);
    try {
      const result = await api.validate(mode, {
        name: state.template.name,
        markdown_source: state.template.content,
        fillings: state.template.fillings,
      });
      dispatch({ type: 'SET_VALIDATION_RESULT', payload: result });
      setResultTab('checks');
      addToast(result.ok ? '检查通过。' : '检查结果已更新。', result.ok ? 'success' : 'info');
      return result;
    } catch (error) {
      addToast(`检查失败：${toErrorMessage(error)}`, 'error');
      return null;
    } finally {
      setChecking(false);
    }
  }

  async function handleDryRun() {
    const validation = await runValidation('dry_run');
    if (!validation?.ok) {
      setResultTab('checks');
      return;
    }
    const result = await executeDraftRun();
    setResultTab(result?.status === 'succeeded' ? 'preview' : 'runs');
  }

  async function handleGenerate() {
    const saved = state.template.id && !state.template.dirty
      ? { id: state.template.id }
      : await saveTemplate();
    if (!saved?.id) return;

    const validation = await runValidation('generate');
    if (!validation?.ok) {
      setResultTab('checks');
      return;
    }
    const result = await executeGenerateRun(saved.id);
    setResultTab(result?.status === 'succeeded' ? 'runs' : 'checks');
  }

  async function handleScanSuggestions() {
    await analyzeSuggestions(state.template.content, { mock_mode: settings.mock_mode });
    dispatch({ type: 'SET_INSPECTOR_TAB', payload: 'suggestions' });
  }

  function handleAcceptSuggestion(suggestion) {
    const next = applySuggestion(state.template.content, state.template.fillings, suggestion);
    dispatch({ type: 'SET_TEMPLATE', payload: { content: next.markdown, fillings: next.fillings } });
    dispatch({ type: 'IGNORE_AI_SUGGESTION', payload: suggestion.id });
    dispatch({ type: 'SET_SELECTED_PLACEHOLDER', payload: suggestion.name });
    dispatch({ type: 'SET_INSPECTOR_TAB', payload: 'placeholders' });
  }

  function handleAcceptAllSuggestions() {
    const next = applyAllSuggestions({
      markdown: state.template.content,
      fillings: state.template.fillings,
      suggestions: state.ui.aiSuggestions,
      ignoredIds: new Set(state.ui.ignoredSuggestionIds),
    });
    dispatch({ type: 'SET_TEMPLATE', payload: { content: next.markdown, fillings: next.fillings } });
    dispatch({ type: 'RESET_AI_SUGGESTIONS' });
    dispatch({ type: 'SET_INSPECTOR_TAB', payload: 'placeholders' });
  }

  function handleConvertSelection(selection) {
    const name = window.prompt('请输入占位符名称', 'new_section');
    if (!name) return;
    const type = window.prompt('请输入 filler type，留空默认为 llm', 'llm') || 'llm';
    const replacement = `{% ${name} %}`;
    const nextMarkdown = `${state.template.content.slice(0, selection.start)}${replacement}${state.template.content.slice(selection.end)}`;
    dispatch({
      type: 'SET_TEMPLATE',
      payload: {
        content: nextMarkdown,
        fillings: {
          ...state.template.fillings,
          [name]: {
            type,
            prompt: `请根据以下原文重写：${selection.text.trim().slice(0, 120)}`,
          },
        },
      },
    });
    dispatch({ type: 'SET_SELECTED_PLACEHOLDER', payload: name });
    dispatch({ type: 'SET_INSPECTOR_TAB', payload: 'placeholders' });
  }

  return (
    <div className="h-screen flex flex-col" style={{ background: 'var(--bg)' }}>
      <header
        className="h-14 shrink-0 px-4 flex items-center justify-between gap-4"
        style={{ borderBottom: '1px solid var(--border)', background: 'var(--surface)' }}
      >
        <div className="flex items-center gap-3 min-w-0">
          <button
            type="button"
            className="h-9 w-9 rounded-md border flex items-center justify-center"
            style={{ borderColor: 'var(--border)', color: 'var(--text-secondary)' }}
            onClick={() => dispatch({ type: 'TOGGLE_SIDEBAR' })}
            title="模板列表"
          >
            <PanelLeft size={16} />
          </button>
          <div className="min-w-0">
            <div className="text-sm font-semibold truncate" style={{ color: 'var(--text)' }}>
              {state.template.name}
            </div>
            <div className="text-xs" style={{ color: 'var(--text-muted)' }}>
              {state.template.dirty
                ? '未保存'
                : (state.template.lastSavedAt
                  ? `已保存 ${state.template.lastSavedAt.slice(0, 16).replace('T', ' ')}`
                  : '未保存')}
            </div>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <ToolbarButton icon={FolderOpen} label="导入" onClick={() => dispatch({ type: 'TOGGLE_IMPORT_DIALOG' })} />
          <ToolbarButton icon={ScanSearch} label="AI 扫描建议" onClick={handleScanSuggestions} busy={analyzing} />
          <ToolbarButton icon={CheckCircle2} label="检查" onClick={() => runValidation('dry_run')} busy={checking} />
          <ToolbarButton icon={Play} label="试运行" onClick={handleDryRun} busy={running} />
          <ToolbarButton icon={FileDown} label="生成 DOCX" primary onClick={handleGenerate} busy={running} />
          <ToolbarButton
            icon={Settings2}
            label="设置"
            onClick={() => dispatch({ type: 'SET_PANEL', payload: state.ui.panel === 'settings' ? null : 'settings' })}
          />
        </div>
      </header>

      <div className="flex-1 flex overflow-hidden">
        {state.ui.sidebar && <TemplateSidebar />}

        <main className="flex-1 min-w-0 grid xl:grid-cols-[minmax(0,1.1fr)_380px] overflow-hidden">
          <section className="min-w-0 flex flex-col overflow-hidden" style={{ borderRight: '1px solid var(--border)' }}>
            <div className="px-5 py-3 flex items-center justify-between" style={{ borderBottom: '1px solid var(--border-subtle)' }}>
              <div>
                <div className="text-sm font-semibold" style={{ color: 'var(--text)' }}>模板编辑</div>
                <div className="text-xs" style={{ color: 'var(--text-muted)' }}>
                  选中文本后可通过右键转换为占位符，点击已有占位符可直接配置。
                </div>
              </div>
              <button
                type="button"
                className="px-3 py-1.5 rounded-md text-sm border"
                style={{ borderColor: 'var(--border)', color: 'var(--text-secondary)', background: 'var(--surface)' }}
                onClick={newTemplate}
              >
                新建
              </button>
            </div>
            <div className="flex-1 min-h-0">
              <MarkdownEditor
                onValidateRequest={() => runValidation('dry_run')}
                onConvertSelection={handleConvertSelection}
                onPlaceholderQuickEdit={handleQuickPlaceholderEdit}
                onOpenFullConfig={handleOpenFullPlaceholderConfig}
              />
            </div>
          </section>

          <aside className="min-w-0 h-full flex flex-col overflow-hidden" style={{ background: 'var(--surface)' }}>
            <div className="px-4 py-3 border-b" style={{ borderColor: 'var(--border)' }}>
              <div className="inline-flex rounded-md p-1 gap-1" style={{ background: 'var(--surface-hover)' }}>
                {[
                  ['prepare', '运行准备'],
                  ['placeholders', '占位卡片'],
                  ['suggestions', 'AI 建议'],
                ].map(([key, label]) => (
                  <button
                    key={key}
                    type="button"
                    onClick={() => dispatch({ type: 'SET_INSPECTOR_TAB', payload: key })}
                    className="px-3 py-1.5 rounded-md text-sm"
                    style={state.ui.inspectorTab === key
                      ? { background: 'var(--surface)', color: 'var(--text)', boxShadow: '0 1px 2px rgba(0,0,0,0.06)' }
                      : { color: 'var(--text-secondary)' }}
                  >
                    {label}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex-1 overflow-auto px-4 py-4">
              {state.ui.inspectorTab === 'prepare' && (
                <div className="space-y-4">
                  <div className="rounded-lg border p-4" style={{ borderColor: 'var(--border)' }}>
                    <div className="text-sm font-semibold mb-3">运行准备</div>
                    <div className="space-y-3">
                      {runPreparation.map((item) => (
                        <div key={item.key} className="flex items-start justify-between gap-3">
                          <div>
                            <div className="text-sm" style={{ color: 'var(--text)' }}>{item.label}</div>
                            <div className="text-xs" style={{ color: 'var(--text-muted)' }}>{item.detail}</div>
                          </div>
                          <span className="text-xs font-medium" style={{ color: item.ready ? 'var(--success)' : 'var(--error)' }}>
                            {item.ready ? '已就绪' : '缺失'}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                  {state.ui.panel === 'settings' && (
                    <SettingsEditor settings={settings} updateSettings={updateSettings} />
                  )}
                </div>
              )}

              {state.ui.inspectorTab === 'placeholders' && (
                <div className="space-y-4">
                  <div className="flex items-center justify-between gap-2">
                    <div className="text-sm font-semibold">占位卡片清单</div>
                    <select
                      value={placeholderFilter}
                      onChange={(event) => setPlaceholderFilter(event.target.value)}
                      className="px-3 py-1.5 rounded-md text-sm border"
                      style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}
                    >
                      <option value="all">全部</option>
                      <option value="unconfigured">未配置</option>
                      <option value="error">错误</option>
                      <option value="pending">待验证</option>
                      <option value="passed">已通过</option>
                    </select>
                  </div>
                  {filteredPlaceholderItems.map((item) => (
                    <PlaceholderCard
                      key={item.name}
                      item={item}
                      schema={schemaMap.get(item.config.type)}
                      schemaLoading={schemaLoading}
                      selected={state.ui.selectedPlaceholder === item.name}
                      onSelect={() => handleOpenFullPlaceholderConfig(item.name)}
                      onUpdateField={updateFieldValue}
                    />
                  ))}
                  {filteredPlaceholderItems.length === 0 && (
                    <div className="text-sm" style={{ color: 'var(--text-muted)' }}>当前筛选条件下没有占位卡片。</div>
                  )}
                </div>
              )}

              {state.ui.inspectorTab === 'suggestions' && (
                <div className="space-y-4">
                  <div className="flex items-center justify-between gap-2">
                    <div className="text-sm font-semibold">AI 扫描建议</div>
                    <button
                      type="button"
                      className="px-3 py-1.5 rounded-md text-sm border"
                      style={{ borderColor: 'var(--border)', color: 'var(--text)' }}
                      onClick={handleAcceptAllSuggestions}
                      disabled={activeSuggestions.length === 0}
                    >
                      全部接受
                    </button>
                  </div>
                  {activeSuggestions.length === 0 ? (
                    <div className="text-sm" style={{ color: 'var(--text-muted)' }}>暂无建议。可以先点击顶部“AI 扫描建议”。</div>
                  ) : (
                    activeSuggestions.map((suggestion) => (
                      <SuggestionCard
                        key={suggestion.id}
                        suggestion={suggestion}
                        onAccept={() => handleAcceptSuggestion(suggestion)}
                        onIgnore={() => dispatch({ type: 'IGNORE_AI_SUGGESTION', payload: suggestion.id })}
                      />
                    ))
                  )}
                </div>
              )}
            </div>
          </aside>
        </main>
      </div>

      <section className="h-[42%] min-h-[280px] border-t flex flex-col" style={{ borderColor: 'var(--border)', background: '#F7F7F5' }}>
        <div className="px-4 py-3 flex items-center justify-between border-b" style={{ borderColor: 'var(--border)' }}>
          <div className="flex items-center gap-2">
            {[
              ['preview', '预览'],
              ['checks', '检查结果'],
              ['runs', '运行记录'],
            ].map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => setResultTab(key)}
                className="px-3 py-1.5 rounded-md text-sm"
                style={resultTab === key
                  ? { background: 'var(--surface)', color: 'var(--text)', boxShadow: '0 1px 2px rgba(0,0,0,0.06)' }
                  : { color: 'var(--text-secondary)' }}
              >
                {label}
              </button>
            ))}
          </div>
          <div className="text-xs" style={{ color: 'var(--text-muted)' }}>{preview.label}</div>
        </div>

        <div className="flex-1 min-h-0 overflow-auto px-4 py-4">
          {resultTab === 'preview' && (
            <div className="mx-auto max-w-[820px] min-h-full rounded-md border bg-white shadow-sm" style={{ borderColor: '#E5E7EB' }}>
              <div className="px-6 py-5 border-b text-xs" style={{ borderColor: '#F0F0F0', color: 'var(--text-muted)' }}>
                {preview.label}
              </div>
              <div className="prose-report a4-preview">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {preview.markdown || '在这里查看模板预览。'}
                </ReactMarkdown>
              </div>
            </div>
          )}

          {resultTab === 'checks' && (
            <div className="space-y-3">
              {validationChecks.length === 0 ? (
                <div className="text-sm" style={{ color: 'var(--text-muted)' }}>尚未执行检查，或当前没有检查项。</div>
              ) : (
                validationChecks.map((check, index) => (
                  <div
                    key={`${check.code}-${index}`}
                    className="rounded-lg border bg-white p-4"
                    style={{ borderColor: check.level === 'error' ? '#FECACA' : '#FDE68A' }}
                  >
                    <div className="flex items-center gap-2 mb-1">
                      {check.level === 'error'
                        ? <XCircle size={16} color="var(--error)" />
                        : <TriangleAlert size={16} color="var(--warning)" />}
                      <span className="text-sm font-medium">{check.message}</span>
                    </div>
                    <div className="text-xs" style={{ color: 'var(--text-muted)' }}>
                      {check.name ? `占位符：${check.name} · ` : ''}
                      范围：{check.scope}
                      {check.location ? ` · 行 ${check.location.line}` : ''}
                    </div>
                  </div>
                ))
              )}
            </div>
          )}

          {resultTab === 'runs' && (
            <div className="space-y-3">
              {(runs.list || []).length === 0 ? (
                <div className="text-sm" style={{ color: 'var(--text-muted)' }}>暂无运行记录。</div>
              ) : (
                runs.list.map((run) => (
                  <div key={run.id} className="rounded-lg border bg-white p-4" style={{ borderColor: 'var(--border)' }}>
                    <div className="flex items-center justify-between gap-3">
                      <div>
                        <div className="text-sm font-semibold">{run.template_name || `运行 #${run.id}`}</div>
                        <div className="text-xs" style={{ color: 'var(--text-muted)' }}>
                          {run.mode === 'dry_run' ? '试运行' : '生成'} · {run.started_at?.slice(0, 19).replace('T', ' ')}
                        </div>
                      </div>
                      <span className="text-xs font-medium" style={{ color: run.status === 'succeeded' ? 'var(--success)' : (run.status === 'failed' ? 'var(--error)' : 'var(--warning)') }}>
                        {run.status}
                      </span>
                    </div>
                    {run.error_summary && (
                      <div className="mt-2 text-sm" style={{ color: 'var(--error)' }}>{run.error_summary}</div>
                    )}
                    {runs.current?.id === run.id && runs.current?.step_logs?.length > 0 && (
                      <div className="mt-3 space-y-1 text-xs" style={{ color: 'var(--text-muted)' }}>
                        {runs.current.step_logs.map((item) => (
                          <div key={`${run.id}-${item.step}-${item.at}`}>{item.step}: {item.message}</div>
                        ))}
                      </div>
                    )}
                  </div>
                ))
              )}
            </div>
          )}
        </div>
      </section>

      <ToastContainer />
      {state.ui.importDialog && <ImportDialog />}
    </div>
  );
}

function ToolbarButton({ icon: Icon, label, onClick, primary = false, busy = false }) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={busy}
      className="h-9 px-3 rounded-md text-sm font-medium inline-flex items-center gap-2 border"
      style={primary
        ? { background: 'var(--accent)', color: '#fff', borderColor: 'var(--accent)' }
        : { background: 'var(--surface)', color: 'var(--text)', borderColor: 'var(--border)', opacity: busy ? 0.6 : 1 }}
    >
      <Icon size={15} />
      {busy ? '处理中…' : label}
    </button>
  );
}

function PlaceholderCard({ item, schema, schemaLoading, selected, onSelect, onUpdateField }) {
  const status = STATUS_META[item.status] || STATUS_META.pending;
  return (
    <div
      className="rounded-lg border p-4 space-y-3"
      style={{
        borderColor: selected ? 'var(--accent)' : 'var(--border)',
        background: selected ? 'rgba(37, 99, 235, 0.04)' : 'var(--surface)',
      }}
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <button type="button" className="text-left" onClick={onSelect}>
            <div className="text-sm font-semibold">{item.name}</div>
          </button>
          <div className="text-xs mt-1" style={{ color: status.tone }}>{status.label}</div>
        </div>
        <div className="text-xs" style={{ color: 'var(--text-muted)' }}>
          {item.location ? `行 ${item.location.line}` : '未定位'}
        </div>
      </div>

      <div>
        <label className="block text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>Type</label>
        <input
          value={item.config.type || ''}
          onChange={(event) => onUpdateField(item.name, { name: 'type', type: 'string' }, event.target.value)}
          className="w-full px-3 py-2 rounded-md text-sm border"
          style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}
          placeholder="例如 llm / rag / table"
        />
      </div>

      {schemaLoading && <div className="text-xs" style={{ color: 'var(--text-muted)' }}>正在加载 schema…</div>}
      {!schemaLoading && schema?.fields?.map((field) => (
        <FieldRenderer
          key={`${item.name}-${field.name}`}
          field={field}
          value={item.config[field.name] ?? field.default ?? ''}
          onChange={(value) => onUpdateField(item.name, field, value)}
        />
      ))}

      {item.checks?.length > 0 && (
        <div className="space-y-1">
          {item.checks.map((check, index) => (
            <div
              key={`${item.name}-${check.code}-${index}`}
              className="text-xs"
              style={{ color: check.level === 'error' ? 'var(--error)' : 'var(--warning)' }}
            >
              {check.message}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function FieldRenderer({ field, value, onChange }) {
  const commonStyle = {
    borderColor: 'var(--border)',
    background: 'var(--surface)',
  };

  return (
    <div>
      <label className="block text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>
        {field.label || field.name}
        {field.required ? ' *' : ''}
      </label>
      {field.type === 'text' ? (
        <textarea
          rows={3}
          value={Array.isArray(value) ? value.join(', ') : value}
          onChange={(event) => onChange(event.target.value)}
          className="w-full px-3 py-2 rounded-md text-sm border"
          style={commonStyle}
          placeholder={field.placeholder || ''}
        />
      ) : field.type === 'select' ? (
        <select
          value={value || ''}
          onChange={(event) => onChange(event.target.value)}
          className="w-full px-3 py-2 rounded-md text-sm border"
          style={commonStyle}
        >
          <option value="">请选择</option>
          {(field.options || []).map((option) => (
            <option key={option.value} value={option.value}>{option.label}</option>
          ))}
        </select>
      ) : field.type === 'boolean' ? (
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={Boolean(value)}
            onChange={(event) => onChange(event.target.checked)}
          />
          启用
        </label>
      ) : (
        <input
          type={field.type === 'number' ? 'number' : 'text'}
          value={Array.isArray(value) ? value.join(', ') : value}
          onChange={(event) => onChange(event.target.value)}
          className="w-full px-3 py-2 rounded-md text-sm border"
          style={commonStyle}
          placeholder={field.placeholder || ''}
        />
      )}
      {field.description ? (
        <div className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>{field.description}</div>
      ) : null}
    </div>
  );
}

function SuggestionCard({ suggestion, onAccept, onIgnore }) {
  return (
    <div className="rounded-lg border p-4 bg-white" style={{ borderColor: 'var(--border)' }}>
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="text-sm font-semibold flex items-center gap-2">
            <Sparkles size={15} color="var(--accent)" />
            {suggestion.name}
          </div>
          <div className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>
            {suggestion.type} · 行 {suggestion.location?.line}
          </div>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            className="px-3 py-1.5 rounded-md text-sm border"
            style={{ borderColor: 'var(--border)' }}
            onClick={onIgnore}
          >
            忽略
          </button>
          <button
            type="button"
            className="px-3 py-1.5 rounded-md text-sm"
            style={{ background: 'var(--accent)', color: '#fff' }}
            onClick={onAccept}
          >
            接受
          </button>
        </div>
      </div>
      <div className="mt-3 text-sm" style={{ color: 'var(--text)' }}>{suggestion.excerpt}</div>
      {suggestion.reason ? (
        <div className="mt-2 text-xs" style={{ color: 'var(--text-muted)' }}>{suggestion.reason}</div>
      ) : null}
    </div>
  );
}

function SettingsEditor({ settings, updateSettings }) {
  return (
    <div className="rounded-lg border p-4 space-y-4" style={{ borderColor: 'var(--border)' }}>
      <div className="text-sm font-semibold">设置</div>
      <SettingsField
        label="LLM 模型"
        value={settings.llm?.model || ''}
        onChange={(value) => updateSettings({ llm: { ...settings.llm, model: value } })}
      />
      <SettingsField
        label="LLM Endpoint"
        value={settings.llm?.endpoint || ''}
        onChange={(value) => updateSettings({ llm: { ...settings.llm, endpoint: value } })}
      />
      <SettingsField
        label="RAGFlow Endpoint"
        value={settings.ragflow?.endpoint || ''}
        onChange={(value) => updateSettings({ ragflow: { ...settings.ragflow, endpoint: value } })}
      />
      <SettingsField
        label="输出目录"
        value={settings.output?.output_dir || ''}
        onChange={(value) => updateSettings({ output: { ...settings.output, output_dir: value } })}
      />
      <label className="flex items-center gap-2 text-sm">
        <input
          type="checkbox"
          checked={Boolean(settings.mock_mode)}
          onChange={(event) => updateSettings({ mock_mode: event.target.checked })}
        />
        Mock 模式
      </label>
    </div>
  );
}

function SettingsField({ label, value, onChange }) {
  return (
    <div>
      <label className="block text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>{label}</label>
      <input
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="w-full px-3 py-2 rounded-md text-sm border"
        style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}
      />
    </div>
  );
}

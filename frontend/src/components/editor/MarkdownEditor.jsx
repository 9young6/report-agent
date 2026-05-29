import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import Editor from '@monaco-editor/react';
import { useWorkbench } from '../../hooks/useWorkbench';
import {
  buildPlaceholderSurfaceMatches,
  findPlaceholderAtOffset,
  getQuickPlaceholderField,
} from '../../utils/editorSurface.js';

function buildDecorations(model, chips) {
  return chips.map((chip) => {
    const startPos = model.getPositionAt(chip.start);
    const endPos = model.getPositionAt(chip.end);
    return {
      range: {
        startLineNumber: startPos.lineNumber,
        startColumn: startPos.column,
        endLineNumber: endPos.lineNumber,
        endColumn: endPos.column,
      },
      options: {
        inlineClassName: chip.className,
        hoverMessage: { value: `**${chip.name}** (${chip.status})` },
      },
    };
  });
}

export default function MarkdownEditor({
  onValidateRequest,
  onConvertSelection,
  onPlaceholderQuickEdit,
  onOpenFullConfig,
}) {
  const { state, dispatch } = useWorkbench();
  const editorRef = useRef(null);
  const decorationsRef = useRef([]);
  const debounceRef = useRef(null);
  const [chipAnchor, setChipAnchor] = useState(null);

  const fillings = useMemo(() => state.template.fillings || {}, [state.template.fillings]);
  const placeholderMetaByName = useMemo(() => {
    const meta = {};
    for (const [name, config] of Object.entries(fillings)) {
      meta[name] = {
        config,
        status: config?.type
          ? (state.ui.validationResult?.checks?.some((check) => check.name === name && check.level === 'error')
            ? 'error'
            : (state.ui.validationResult ? 'passed' : 'pending'))
          : 'unconfigured',
      };
    }
    return meta;
  }, [fillings, state.ui.validationResult]);

  const chips = useMemo(() => buildPlaceholderSurfaceMatches({
    markdown: state.template.content,
    placeholderMetaByName,
    selectedPlaceholder: state.ui.selectedPlaceholder,
    selectedPlaceholderRange: state.ui.selectedPlaceholderRange,
    sourceMode: state.ui.sourceMode,
  }), [
    placeholderMetaByName,
    state.template.content,
    state.ui.selectedPlaceholder,
    state.ui.selectedPlaceholderRange,
    state.ui.sourceMode,
  ]);

  const activePlaceholder = useMemo(() => {
    if (!state.ui.selectedPlaceholder) return null;
    const config = state.template.fillings?.[state.ui.selectedPlaceholder] || {};
    const quickField = getQuickPlaceholderField(config.type || 'llm');
    return {
      name: state.ui.selectedPlaceholder,
      config,
      quickField,
      status: placeholderMetaByName[state.ui.selectedPlaceholder]?.status || 'pending',
    };
  }, [placeholderMetaByName, state.template.fillings, state.ui.selectedPlaceholder]);

  const updateDecorations = useCallback(() => {
    const editor = editorRef.current;
    const model = editor?.getModel();
    if (!editor || !model) return;
    decorationsRef.current = editor.deltaDecorations(
      decorationsRef.current,
      buildDecorations(model, chips),
    );
  }, [chips]);

  const recomputeAnchor = useCallback(() => {
    const editor = editorRef.current;
    const model = editor?.getModel();
    if (!editor || !model || state.ui.sourceMode || !state.ui.selectedPlaceholderRange) {
      setChipAnchor(null);
      return;
    }

    const target = chips.find((chip) =>
      chip.start === state.ui.selectedPlaceholderRange.start
      && chip.end === state.ui.selectedPlaceholderRange.end,
    );
    if (!target) {
      setChipAnchor(null);
      return;
    }

    const position = model.getPositionAt(target.start);
    const visible = editor.getScrolledVisiblePosition(position);
    if (!visible) {
      setChipAnchor(null);
      return;
    }

    setChipAnchor({ top: visible.top + visible.height, left: visible.left });
  }, [chips, state.ui.selectedPlaceholderRange, state.ui.sourceMode]);

  const scheduleValidation = useMemo(() => {
    return () => {
      if (!onValidateRequest) return;
      clearTimeout(debounceRef.current);
      debounceRef.current = setTimeout(onValidateRequest, 400);
    };
  }, [onValidateRequest]);

  const handleChange = useCallback((value) => {
    dispatch({ type: 'SET_TEMPLATE', payload: { content: value || '' } });
    scheduleValidation();
  }, [dispatch, scheduleValidation]);

  const applySelection = useCallback((hit) => {
    dispatch({ type: 'SET_SELECTED_PLACEHOLDER', payload: hit.name });
    dispatch({
      type: 'SET_SELECTED_PLACEHOLDER_RANGE',
      payload: { name: hit.name, start: hit.start, end: hit.end },
    });
    dispatch({ type: 'SET_INSPECTOR_TAB', payload: 'placeholders' });
  }, [dispatch]);

  const handleEditorMount = useCallback((editor) => {
    editorRef.current = editor;

    editor.onMouseDown((event) => {
      const position = event.target.position;
      const model = editor.getModel();
      if (!position || !model || state.ui.sourceMode) return;

      const hit = findPlaceholderAtOffset(model.getValue(), model.getOffsetAt(position));
      if (!hit) return;

      applySelection(hit);
      onOpenFullConfig?.(hit.name);
    });

    editor.addAction({
      id: 'convert-selection-placeholder',
      label: '转换为占位符',
      contextMenuGroupId: 'navigation',
      run() {
        const selection = editor.getSelection();
        const model = editor.getModel();
        if (!selection || !model || selection.isEmpty() || !onConvertSelection) return;
        onConvertSelection({
          text: model.getValueInRange(selection),
          start: model.getOffsetAt(selection.getStartPosition()),
          end: model.getOffsetAt(selection.getEndPosition()),
        });
      },
    });

    updateDecorations();
    recomputeAnchor();
  }, [applySelection, onConvertSelection, recomputeAnchor, state.ui.sourceMode, updateDecorations, onOpenFullConfig]);

  useEffect(() => {
    updateDecorations();
  }, [updateDecorations]);

  useEffect(() => () => clearTimeout(debounceRef.current), []);

  useEffect(() => {
    const editor = editorRef.current;
    if (!editor) return;
    editor.updateOptions({ readOnly: false });
    updateDecorations();
    recomputeAnchor();
  }, [recomputeAnchor, state.ui.sourceMode, updateDecorations]);

  const quickFieldType = activePlaceholder?.config?.type || 'llm';

  return (
    <div className="h-full w-full min-w-0 relative">
      <div className="absolute left-4 top-3 z-20 flex items-center gap-2">
        <button
          type="button"
          className="px-3 py-1.5 rounded-md text-xs border"
          style={{
            borderColor: state.ui.sourceMode ? 'var(--accent)' : 'var(--border)',
            background: state.ui.sourceMode ? 'var(--accent-bg)' : 'var(--surface)',
            color: state.ui.sourceMode ? 'var(--accent)' : 'var(--text-secondary)',
          }}
          onClick={() => {
            const next = !state.ui.sourceMode;
            dispatch({ type: 'SET_EDITOR_SOURCE_MODE', payload: next });
            if (!next) {
              recomputeAnchor();
            } else {
              setChipAnchor(null);
            }
          }}
        >
          {state.ui.sourceMode ? '源码模式' : 'Chip 视图'}
        </button>
        {activePlaceholder && !state.ui.sourceMode && (
          <button
            type="button"
            className="px-3 py-1.5 rounded-md text-xs border"
            style={{ borderColor: 'var(--border)', background: 'var(--surface)', color: 'var(--text-secondary)' }}
            onClick={() => onOpenFullConfig?.(activePlaceholder.name)}
          >
            更多
          </button>
        )}
      </div>

      <Editor
        height="100%"
        defaultLanguage="markdown"
        value={state.template.content}
        onChange={handleChange}
        onMount={handleEditorMount}
        options={{
          minimap: { enabled: false },
          wordWrap: 'on',
          lineNumbers: 'on',
          padding: { top: 48, bottom: 24, left: 120, right: 120 },
          fontSize: 15,
          lineHeight: 26,
          fontFamily: "'JetBrains Mono', monospace",
          renderLineHighlight: 'line',
          scrollbar: { vertical: 'auto', horizontal: 'auto' },
          glyphMargin: false,
          folding: false,
          automaticLayout: true,
          readOnly: false,
        }}
        theme="vs"
      />

      {state.ui.selectedPlaceholder && !state.ui.sourceMode && chipAnchor && activePlaceholder && (
        <div className="placeholder-popover" style={{ top: chipAnchor.top + 8, left: chipAnchor.left, width: 320 }}>
          <div className="flex items-start justify-between gap-3">
            <div>
              <div className="text-sm font-semibold">{activePlaceholder.name}</div>
              <div className="text-xs mt-1" style={{ color: 'var(--text-muted)' }}>
                {activePlaceholder.status}
              </div>
            </div>
            <button
              type="button"
              className="text-xs px-2 py-1 rounded border"
              style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}
              onClick={() => onOpenFullConfig?.(activePlaceholder.name)}
            >
              更多
            </button>
          </div>

          {activePlaceholder.quickField ? (
            <div className="mt-3">
              <label className="block text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>
                {activePlaceholder.quickField.label}
              </label>
              <select
                className="w-full px-3 py-2 rounded-md text-sm border mb-2"
                style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}
                value={quickFieldType}
                onChange={(event) => onPlaceholderQuickEdit?.(activePlaceholder.name, 'type', event.target.value)}
              >
                <option value="llm">LLM</option>
                <option value="rag">RAG</option>
                <option value="calc">Calc</option>
                <option value="table">Table</option>
                <option value="db">DB</option>
                <option value="image">Image</option>
              </select>
              {activePlaceholder.quickField.inputType === 'textarea' ? (
                <textarea
                  rows={activePlaceholder.quickField.rows || 3}
                  className="w-full px-3 py-2 rounded-md text-sm border"
                  style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}
                  placeholder={activePlaceholder.quickField.placeholder}
                  value={activePlaceholder.config?.[activePlaceholder.quickField.name] || ''}
                  onChange={(event) => onPlaceholderQuickEdit?.(activePlaceholder.name, activePlaceholder.quickField.name, event.target.value)}
                />
              ) : (
                <input
                  className="w-full px-3 py-2 rounded-md text-sm border"
                  style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}
                  placeholder={activePlaceholder.quickField.placeholder}
                  value={activePlaceholder.config?.[activePlaceholder.quickField.name] || ''}
                  onChange={(event) => onPlaceholderQuickEdit?.(activePlaceholder.name, activePlaceholder.quickField.name, event.target.value)}
                />
              )}
            </div>
          ) : null}

          <div className="mt-3 flex items-center justify-between">
            <button
              type="button"
              className="text-xs px-2 py-1 rounded border"
              style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}
              onClick={() => {
                dispatch({ type: 'SET_SELECTED_PLACEHOLDER', payload: null });
                dispatch({ type: 'SET_SELECTED_PLACEHOLDER_RANGE', payload: null });
                setChipAnchor(null);
              }}
            >
              关闭
            </button>
            <span className="text-xs" style={{ color: 'var(--text-muted)' }}>
              右侧可继续完整配置
            </span>
          </div>
        </div>
      )}
    </div>
  );
}

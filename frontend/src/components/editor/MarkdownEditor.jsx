import { useCallback, useEffect, useMemo, useRef } from 'react';
import Editor from '@monaco-editor/react';
import { useWorkbench } from '../../hooks/useWorkbench';

function buildDecorations(model, fillings, selectedPlaceholder) {
  const content = model.getValue();
  const regex = /\{%\s*(\w+)(?:\s+[^}]*)?\s*%\}/g;
  const decorations = [];
  let match;

  while ((match = regex.exec(content)) !== null) {
    const startPos = model.getPositionAt(match.index);
    const endPos = model.getPositionAt(match.index + match[0].length);
    const name = match[1];
    const fillingType = fillings[name]?.type;
    const selectedClass = selectedPlaceholder === name ? ' placeholder-pill-selected' : '';
    const typeClass = fillingType ? `placeholder-pill-${fillingType}` : 'placeholder-pill-unconfigured';
    decorations.push({
      range: {
        startLineNumber: startPos.lineNumber,
        startColumn: startPos.column,
        endLineNumber: endPos.lineNumber,
        endColumn: endPos.column,
      },
      options: {
        inlineClassName: `placeholder-pill ${typeClass}${selectedClass}`,
        hoverMessage: { value: `**${name}** (${fillingType || '未配置'})` },
      },
    });
  }

  return decorations;
}

export default function MarkdownEditor({ onValidateRequest, onConvertSelection }) {
  const { state, dispatch } = useWorkbench();
  const editorRef = useRef(null);
  const decorationsRef = useRef([]);
  const debounceRef = useRef(null);
  const fillings = useMemo(() => state.template.fillings || {}, [state.template.fillings]);

  const updateDecorations = useCallback(() => {
    const editor = editorRef.current;
    const model = editor?.getModel();
    if (!editor || !model) return;
    decorationsRef.current = editor.deltaDecorations(
      decorationsRef.current,
      buildDecorations(model, fillings, state.ui.selectedPlaceholder),
    );
  }, [fillings, state.ui.selectedPlaceholder]);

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

  const handleEditorMount = useCallback((editor) => {
    editorRef.current = editor;

    editor.onMouseDown((event) => {
      const position = event.target.position;
      const model = editor.getModel();
      if (!position || !model) return;

      const offset = model.getOffsetAt(position);
      const content = model.getValue();
      const regex = /\{%\s*(\w+)(?:\s+[^}]*)?\s*%\}/g;
      let match;
      while ((match = regex.exec(content)) !== null) {
        const start = match.index;
        const end = match.index + match[0].length;
        if (offset >= start && offset <= end) {
          dispatch({ type: 'SET_SELECTED_PLACEHOLDER', payload: match[1] });
          dispatch({ type: 'SET_INSPECTOR_TAB', payload: 'placeholders' });
          break;
        }
      }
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
  }, [dispatch, onConvertSelection, updateDecorations]);

  useEffect(() => {
    updateDecorations();
  }, [updateDecorations]);

  useEffect(() => {
    return () => clearTimeout(debounceRef.current);
  }, []);

  return (
    <div className="h-full w-full min-w-0">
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
          padding: { top: 24, bottom: 24 },
          fontSize: 15,
          lineHeight: 26,
          fontFamily: "'JetBrains Mono', monospace",
          renderLineHighlight: 'line',
          scrollbar: { vertical: 'auto', horizontal: 'auto' },
          glyphMargin: false,
          folding: false,
          automaticLayout: true,
        }}
        theme="vs"
      />
    </div>
  );
}

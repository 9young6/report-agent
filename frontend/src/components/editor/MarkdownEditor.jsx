import { useRef, useCallback, useEffect } from 'react';
import Editor from '@monaco-editor/react';
import { useWorkbench } from '../../hooks/useWorkbench';
import { extractPlaceholders } from '../../utils/parser';

function buildDecorations(model, fillings, selectedPlaceholder) {
  const content = model.getValue();
  const placeholders = extractPlaceholders(content);
  return placeholders.map(({ name, start, end }) => {
    const startPos = model.getPositionAt(start);
    const endPos = model.getPositionAt(end);
    const fillingType = fillings?.[name]?.type;
    const typeClass = fillingType ? `placeholder-pill-${fillingType}` : 'placeholder-pill-unconfigured';
    const selectedClass = selectedPlaceholder === name ? ' placeholder-pill-selected' : '';
    return {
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
    };
  });
}

export default function MarkdownEditor() {
  const { state, dispatch } = useWorkbench();
  const editorRef = useRef(null);
  const decorationsRef = useRef([]);

  const applyDecorations = useCallback(() => {
    const editor = editorRef.current;
    if (!editor) return;
    const model = editor.getModel();
    if (!model) return;
    const decorations = buildDecorations(model, state.template.fillings, state.ui.selectedPlaceholder);
    decorationsRef.current = editor.deltaDecorations(decorationsRef.current, decorations);
  }, [state.template.fillings, state.ui.selectedPlaceholder]);

  const handleChange = useCallback((value) => {
    dispatch({ type: 'SET_TEMPLATE', payload: { content: value || '' } });
  }, [dispatch]);

  const handleEditorMount = useCallback((editor) => {
    editorRef.current = editor;
    editor.onMouseDown((event) => {
      const position = event.target.position;
      if (!position) return;
      const model = editor.getModel();
      if (!model) return;
      const line = model.getLineContent(position.lineNumber);
      const regex = /\{%\s*(\w+)(?:\s+[^}]*)?\s*%\}/g;
      let match;
      while ((match = regex.exec(line)) !== null) {
        const startCol = match.index + 1;
        const endCol = match.index + match[0].length + 1;
        if (position.column >= startCol && position.column <= endCol) {
          dispatch({ type: 'SET_SELECTED_PLACEHOLDER', payload: match[1] });
          dispatch({ type: 'SET_PANEL', payload: 'filling' });
          break;
        }
      }
    });
    applyDecorations();
  }, [applyDecorations, dispatch]);

  useEffect(() => {
    if (editorRef.current) {
      applyDecorations();
    }
  }, [applyDecorations]);

  return (
    <div style={{ height: '100%', padding: '0 120px' }}>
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
          padding: { top: 48, bottom: 48 },
          fontSize: 16,
          lineHeight: 28,
          fontFamily: "'Noto Serif SC', Georgia, serif",
          renderLineHighlight: 'none',
          overviewRulerLanes: 0,
          hideCursorInOverviewRuler: true,
          scrollbar: { vertical: 'auto', horizontal: 'hidden' },
          lineDecorationsWidth: 0,
          lineNumbersMinChars: 0,
          glyphMargin: false,
          folding: false,
          contextmenu: false,
        }}
        theme="vs"
      />
    </div>
  );
}

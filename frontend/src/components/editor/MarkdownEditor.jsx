import { useRef, useCallback, useEffect } from 'react';
import Editor from '@monaco-editor/react';
import { useWorkbench } from '../../context/WorkbenchContext';

export default function MarkdownEditor() {
  const { state, dispatch } = useWorkbench();
  const editorRef = useRef(null);
  const decorationsRef = useRef([]);

  const handleChange = useCallback((value) => {
    dispatch({ type: 'SET_TEMPLATE', payload: { content: value || '' } });
  }, [dispatch]);

  // Apply placeholder decorations
  const applyDecorations = useCallback((editor) => {
    const model = editor.getModel();
    if (!model) return;
    const content = model.getValue();
    const regex = /\{%\s*(\w+)(?:\s+[^}]*)?\s*%\}/g;
    const newDecorations = [];
    let match;
    while ((match = regex.exec(content)) !== null) {
      const startPos = model.getPositionAt(match.index);
      const endPos = model.getPositionAt(match.index + match[0].length);
      // Determine type from fillings config
      const name = match[1];
      const fillingType = state.template.fillings?.[name]?.type;
      const typeClass = fillingType ? `placeholder-pill-${fillingType}` : 'placeholder-pill-unconfigured';
      newDecorations.push({
        range: {
          startLineNumber: startPos.lineNumber,
          startColumn: startPos.column,
          endLineNumber: endPos.lineNumber,
          endColumn: endPos.column,
        },
        options: {
          inlineClassName: `placeholder-pill ${typeClass}`,
          hoverMessage: { value: `**${name}** (${fillingType || '未配置'})` },
        },
      });
    }
    decorationsRef.current = editor.deltaDecorations(decorationsRef.current, newDecorations);
  }, [state.template.fillings]);

  const handleEditorMount = useCallback((editor) => {
    editorRef.current = editor;

    // Click handler for placeholder detection
    editor.onMouseDown((e) => {
      const position = e.target.position;
      if (!position) return;
      const model = editor.getModel();
      if (!model) return;
      const line = model.getLineContent(position.lineNumber);
      const regex = /\{%\s*(\w+)(?:\s+[^}]*)?\s*%\}/g;
      let m;
      while ((m = regex.exec(line)) !== null) {
        const startCol = m.index + 1;
        const endCol = m.index + m[0].length + 1;
        if (position.column >= startCol && position.column <= endCol) {
          dispatch({ type: 'SET_SELECTED_PLACEHOLDER', payload: m[1] });
          dispatch({ type: 'SET_PANEL', payload: 'filling' });
          break;
        }
      }
    });

    // Apply initial decorations
    applyDecorations(editor);
  }, [dispatch, applyDecorations]);

  // Re-apply decorations when fillings change
  useEffect(() => {
    if (editorRef.current) {
      applyDecorations(editorRef.current);
    }
  }, [state.template.fillings, applyDecorations]);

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

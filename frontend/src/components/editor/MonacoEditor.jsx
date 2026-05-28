import { useRef, useCallback, useEffect } from 'react';
import Editor from '@monaco-editor/react';
import { getPlaceholderClass } from '../../utils/placeholderRegistry';

const PLACEHOLDER_STYLES = `
.monaco-editor .placeholder-pill {
  font-family: 'JetBrains Mono', monospace !important;
  font-weight: 500 !important;
  font-size: 0.82em !important;
  letter-spacing: 0.02em !important;
  border-bottom: 2px solid transparent !important;
  padding: 0 2px !important;
  text-decoration: none !important;
}
.monaco-editor .placeholder-pill-llm {
  color: #6BB5FF !important;
  border-bottom-color: #6BB5FF !important;
  background: rgba(107, 181, 255, 0.08) !important;
}
.monaco-editor .placeholder-pill-rag {
  color: #B794F6 !important;
  border-bottom-color: #B794F6 !important;
  background: rgba(183, 148, 246, 0.08) !important;
}
.monaco-editor .placeholder-pill-calc {
  color: #B8860B !important;
  border-bottom-color: #B8860B !important;
  background: rgba(212, 168, 67, 0.08) !important;
}
.monaco-editor .placeholder-pill-table {
  color: #16A34A !important;
  border-bottom-color: #16A34A !important;
  background: rgba(74, 222, 128, 0.08) !important;
}
.monaco-editor .placeholder-pill-db {
  color: #DC2626 !important;
  border-bottom-color: #DC2626 !important;
  background: rgba(251, 113, 133, 0.08) !important;
}
.monaco-editor .placeholder-pill-image {
  color: #22D3EE !important;
  border-bottom-color: #22D3EE !important;
  background: rgba(34, 211, 238, 0.08) !important;
}
.monaco-editor .placeholder-pill-unconfigured {
  color: #A8A29E !important;
  border-bottom-color: #A8A29E !important;
}
`;

function injectStyles() {
  const styleId = 'placeholder-pill-styles';
  if (document.getElementById(styleId)) {
    return;
  }
  const style = document.createElement('style');
  style.id = styleId;
  style.textContent = PLACEHOLDER_STYLES;
  document.head.appendChild(style);
}

function MonacoEditor({ value, onChange, fillings, onPlaceholderClick, onMount: onMountProp }) {
  const editorRef = useRef(null);
  const decorationsRef = useRef([]);
  const monacoRef = useRef(null);

  const updateDecorations = useCallback(() => {
    const editor = editorRef.current;
    if (!editor) {
      return;
    }

    const model = editor.getModel();
    if (!model) {
      return;
    }

    const text = model.getValue();
    const regex = /\{%\s*(\w+)(?:[\s\S]*?)%\}/g;
    const nextDecorations = [];

    let match;
    while ((match = regex.exec(text)) !== null) {
      const name = match[1];
      const type = fillings[name]?.type || null;
      const start = model.getPositionAt(match.index);
      const end = model.getPositionAt(match.index + match[0].length);

      nextDecorations.push({
        range: new monacoRef.current.Range(start.lineNumber, start.column, end.lineNumber, end.column),
        options: {
          inlineClassName: getPlaceholderClass(type),
          hoverMessage: { value: `占位符 **${name}**\n\n类型: ${type || '未配置'}` },
          stickiness: monacoRef.current.editor.TrackedRangeStickiness.NeverGrowsWhenTypingAtEdges,
        },
      });
    }

    decorationsRef.current = editor.deltaDecorations(decorationsRef.current, nextDecorations);
  }, [fillings]);

  const handleEditorDidMount = useCallback((editor, monaco) => {
    editorRef.current = editor;
    monacoRef.current = monaco;

    injectStyles();
    monaco.editor.setTheme('vs');

    monaco.languages.registerCompletionItemProvider('markdown', {
      triggerCharacters: ['{'],
      provideCompletionItems: (model, position) => {
        const textBefore = model.getValueInRange({
          startLineNumber: position.lineNumber,
          startColumn: 1,
          endLineNumber: position.lineNumber,
          endColumn: position.column,
        });

        if (textBefore.endsWith('{%') || textBefore.endsWith('{')) {
          const suggestions = Object.keys(fillings).map((name) => ({
            label: name,
            kind: monaco.languages.CompletionItemKind.Variable,
            insertText: `${name} %}`,
            detail: fillings[name]?.type || 'unconfigured',
          }));

          return { suggestions };
        }

        return { suggestions: [] };
      },
    });

    const disposable = editor.onDidChangeModelContent(() => {
      onChange(editor.getValue());
    });

    editor.onMouseDown((event) => {
      if (event.target.type !== monaco.editor.MouseTargetType.CONTENT_TEXT) {
        return;
      }

      const position = event.target.position;
      if (!position) {
        return;
      }

      const model = editor.getModel();
      const lineText = model.getLineContent(position.lineNumber);
      const regex = /\{%\s*(\w+)(?:[\s\S]*?)%\}/g;
      let match;

      while ((match = regex.exec(lineText)) !== null) {
        const start = match.index;
        const end = match.index + match[0].length;
        if (position.column - 1 >= start && position.column - 1 <= end) {
          onPlaceholderClick?.(match[1]);
          break;
        }
      }
    });

    updateDecorations();
    onMountProp?.(editor);

    return () => disposable.dispose();
  }, [fillings, onChange, onMountProp, onPlaceholderClick, updateDecorations]);

  useEffect(() => {
    updateDecorations();
  }, [updateDecorations]);

  return (
    <div className="h-full w-full">
      <Editor
        height="100%"
        defaultLanguage="markdown"
        value={value}
        theme="vs"
        onMount={handleEditorDidMount}
        options={{
          minimap: { enabled: false },
          fontSize: 14,
          fontFamily: "'JetBrains Mono', 'Noto Serif SC', monospace",
          lineNumbers: 'on',
          wordWrap: 'on',
          automaticLayout: true,
          scrollBeyondLastLine: false,
          padding: { top: 16, bottom: 16 },
          suggestOnTriggerCharacters: true,
          quickSuggestions: true,
          folding: true,
          renderLineHighlight: 'line',
          matchBrackets: 'always',
          bracketPairColorization: { enabled: true },
          largeFileOptimizations: true,
        }}
      />
    </div>
  );
}

export default MonacoEditor;

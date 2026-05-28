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
    dispatch({ type: 'TOGGLE_IMPORT_DIALOG' });
  };

  const handlePaste = async () => {
    if (!pasteText.trim()) return;
    await analyze(pasteText, false);
    dispatch({ type: 'TOGGLE_IMPORT_DIALOG' });
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center"
      style={{ background: 'rgba(0,0,0,0.3)' }}
      onClick={(e) => { if (e.target === e.currentTarget) dispatch({ type: 'TOGGLE_IMPORT_DIALOG' }); }}
    >
      <div className="rounded-lg shadow-xl w-[480px]" style={{ background: 'var(--surface)' }}>
        <div className="flex items-center justify-between p-4" style={{ borderBottom: '1px solid var(--border)' }}>
          <h3 className="text-sm font-medium" style={{ color: 'var(--text)' }}>导入文件</h3>
          <button onClick={() => dispatch({ type: 'TOGGLE_IMPORT_DIALOG' })} style={{ color: 'var(--text-muted)' }}>
            <X size={16} />
          </button>
        </div>
        <div className="flex" style={{ borderBottom: '1px solid var(--border)' }}>
          <button
            onClick={() => setTab('file')}
            className="flex-1 px-4 py-2.5 text-sm font-medium"
            style={tab === 'file' ? { color: 'var(--accent)', borderBottom: '2px solid var(--accent)' } : { color: 'var(--text-muted)' }}
          >
            <FileText size={14} className="inline mr-1.5 -mt-0.5" /> 上传文件
          </button>
          <button
            onClick={() => setTab('paste')}
            className="flex-1 px-4 py-2.5 text-sm font-medium"
            style={tab === 'paste' ? { color: 'var(--accent)', borderBottom: '2px solid var(--accent)' } : { color: 'var(--text-muted)' }}
          >
            <Clipboard size={14} className="inline mr-1.5 -mt-0.5" /> 粘贴文本
          </button>
        </div>
        <div className="p-4">
          {tab === 'file' ? (
            <div>
              <input ref={fileRef} type="file" accept=".md,.txt,.docx" onChange={handleFile} className="hidden" />
              <button
                onClick={() => fileRef.current?.click()}
                disabled={analyzing}
                className="w-full py-10 rounded-lg text-sm"
                style={{ border: '2px dashed var(--border)', color: 'var(--text-muted)', opacity: analyzing ? 0.5 : 1 }}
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
                rows={10}
                placeholder="粘贴 Markdown 文本..."
                className="w-full px-3 py-2 rounded-md text-sm"
                style={{ border: '1px solid var(--border)', fontFamily: 'var(--font-mono)', fontSize: '13px', resize: 'vertical' }}
              />
              <button
                onClick={handlePaste}
                disabled={analyzing || !pasteText.trim()}
                className="mt-3 w-full py-2 rounded-md text-sm font-medium"
                style={{ background: 'var(--accent)', color: '#fff', opacity: analyzing || !pasteText.trim() ? 0.5 : 1 }}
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

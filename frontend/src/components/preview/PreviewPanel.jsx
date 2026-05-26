import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

function PreviewPanel({ content, loading, error }) {
  return (
    <div className="h-full flex flex-col">
      <div
        className="px-3 py-2 text-[10px] font-medium uppercase tracking-[0.15em] select-none"
        style={{
          color: '#6B6B70',
          borderBottom: '1px solid #2A2A2E',
          fontFamily: "'JetBrains Mono', monospace",
        }}
      >
        预览
      </div>
      <div className="flex-1 overflow-y-auto px-4 py-4">
        {loading && (
          <div className="flex items-center justify-center h-full" style={{ color: '#6B6B70' }}>
            <div
              className="animate-spin h-4 w-4 mr-2"
              style={{
                border: '1px solid #2A2A2E',
                borderTopColor: '#D4A843',
              }}
            />
            <span className="text-xs" style={{ fontFamily: "'JetBrains Mono', monospace" }}>生成中...</span>
          </div>
        )}
        {error && !loading && (
          <div
            className="p-3 text-xs"
            style={{
              backgroundColor: 'rgba(251, 113, 133, 0.06)',
              border: '1px solid rgba(251, 113, 133, 0.2)',
              color: '#FB7185',
            }}
          >
            <p className="font-medium" style={{ fontFamily: "'JetBrains Mono', monospace" }}>生成失败</p>
            <p className="mt-1 text-[11px]" style={{ color: '#FB7185aa' }}>{error}</p>
          </div>
        )}
        {content && !loading && (
          <div className="prose prose-invert prose-sm max-w-none">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {content}
            </ReactMarkdown>
          </div>
        )}
        {!content && !loading && !error && (
          <div className="flex items-center justify-center h-full text-xs" style={{ color: '#4A4A4E', fontFamily: "'JetBrains Mono', monospace" }}>
            点击「预览」查看效果
          </div>
        )}
      </div>
    </div>
  );
}

export default PreviewPanel;

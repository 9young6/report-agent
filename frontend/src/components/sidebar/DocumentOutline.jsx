import { extractOutline } from '../../utils/parser';

function DocumentOutline({ text, onNavigate }) {
  const headings = extractOutline(text);

  if (headings.length === 0) {
    return (
      <div className="px-3 py-4 text-sm text-gray-500 text-center">
        暂无标题
      </div>
    );
  }

  return (
    <div className="h-full flex flex-col">
      <div className="px-3 py-2 text-xs font-semibold text-gray-400 uppercase tracking-wider border-b border-gray-700">
        文档大纲
      </div>
      <div className="flex-1 overflow-y-auto py-2">
        <div className="space-y-0.5">
          {headings.map((h, i) => (
            <button
              key={i}
              onClick={() => onNavigate(h.line)}
              className="w-full text-left px-3 py-1 text-sm text-gray-400 hover:text-gray-100 hover:bg-gray-800 transition-colors truncate"
              style={{ paddingLeft: `${8 + (h.level - 1) * 12}px` }}
            >
              {h.text}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

export default DocumentOutline;

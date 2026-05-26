import { Plus } from 'lucide-react';
import { PRESET_TEMPLATES } from '../../utils/placeholderRegistry';

function PlaceholderPalette({ onInsert }) {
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
        占位符模板
      </div>
      <div className="flex-1 overflow-y-auto py-1 px-1">
        <div>
          {PRESET_TEMPLATES.map((template) => (
            <button
              key={template.name}
              onClick={() => onInsert(template.name)}
              className="w-full flex items-center gap-2 px-2 py-1.5 text-xs text-left transition-colors"
              style={{
                color: '#6B6B70',
                fontFamily: "'JetBrains Mono', monospace",
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.backgroundColor = '#1A1A1D';
                e.currentTarget.style.color = '#E8E6E1';
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.backgroundColor = 'transparent';
                e.currentTarget.style.color = '#6B6B70';
              }}
            >
              <Plus size={11} className="shrink-0" style={{ color: '#4A4A4E' }} />
              <div className="min-w-0">
                <div className="truncate">{template.name}</div>
                <div className="text-[10px]" style={{ color: '#4A4A4E' }}>{template.description}</div>
              </div>
            </button>
          ))}
        </div>
        <div className="mt-2 px-2 text-[10px]" style={{ color: '#4A4A4E' }}>
          点击插入占位符
        </div>
      </div>
    </div>
  );
}

export default PlaceholderPalette;

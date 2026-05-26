import { Hash } from 'lucide-react';
import { FILLER_TYPES } from '../../utils/placeholderRegistry';

function PlaceholderNavigator({ template, fillings, activePlaceholder, onSelect }) {
  const names = [];
  const seen = new Set();
  const regex = /\{%\s*(\w+)(?:[\s\S]*?)%\}/g;
  let match;
  while ((match = regex.exec(template)) !== null) {
    if (!seen.has(match[1])) {
      seen.add(match[1]);
      names.push(match[1]);
    }
  }

  return (
    <div className="h-1/2 flex flex-col">
      <div
        className="px-3 py-2 text-[10px] font-medium uppercase tracking-[0.15em] select-none"
        style={{
          color: '#6B6B70',
          borderBottom: '1px solid #2A2A2E',
          fontFamily: "'JetBrains Mono', monospace",
        }}
      >
        占位符导航
      </div>
      <div className="flex-1 overflow-y-auto py-1">
        {names.length === 0 ? (
          <div className="px-3 py-4 text-xs text-center" style={{ color: '#4A4A4E' }}>
            文档中暂无占位符
          </div>
        ) : (
          <div>
            {names.map((name) => {
              const type = fillings[name]?.type;
              const color = type ? FILLER_TYPES[type]?.color : '#4A4A4E';
              const label = type ? FILLER_TYPES[type]?.label : '未配置';
              const isActive = activePlaceholder === name;

              return (
                <button
                  key={name}
                  onClick={() => onSelect(name)}
                  className="w-full flex items-center gap-2 px-3 py-1.5 text-xs text-left transition-colors"
                  style={{
                    backgroundColor: isActive ? '#1A1A1D' : 'transparent',
                    color: isActive ? '#E8E6E1' : '#6B6B70',
                    fontFamily: "'JetBrains Mono', monospace",
                    borderLeft: isActive ? '2px solid #D4A843' : '2px solid transparent',
                  }}
                  onMouseEnter={(e) => {
                    if (!isActive) e.currentTarget.style.color = '#E8E6E1';
                  }}
                  onMouseLeave={(e) => {
                    if (!isActive) e.currentTarget.style.color = '#6B6B70';
                  }}
                >
                  <Hash size={11} style={{ color, flexShrink: 0 }} />
                  <span className="truncate">{name}</span>
                  <span
                    className="ml-auto text-[9px] px-1 py-px font-medium shrink-0"
                    style={{
                      backgroundColor: `${color}15`,
                      color: color,
                      border: `1px solid ${color}30`,
                      fontFamily: "'JetBrains Mono', monospace",
                    }}
                  >
                    {label}
                  </span>
                </button>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}

export default PlaceholderNavigator;

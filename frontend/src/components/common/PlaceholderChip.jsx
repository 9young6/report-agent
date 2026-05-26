import { FILLER_TYPES } from '../../utils/placeholderRegistry';

function PlaceholderChip({ name, type, onClick }) {
  const color = type ? FILLER_TYPES[type]?.color : '#6B7280';
  const label = type ? FILLER_TYPES[type]?.label : '未配置';

  return (
    <button
      onClick={onClick}
      className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium transition-opacity hover:opacity-80"
      style={{
        backgroundColor: `${color}22`,
        color: color,
        border: `1px solid ${color}44`,
      }}
    >
      <span>{name}</span>
      <span className="opacity-70">({label})</span>
    </button>
  );
}

export default PlaceholderChip;

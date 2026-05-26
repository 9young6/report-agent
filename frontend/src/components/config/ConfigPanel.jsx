import { X } from 'lucide-react';
import { FILLER_TYPES } from '../../utils/placeholderRegistry';
import { labelStyle, inputBase, inputStyle } from './configPanelStyles';
import LLMForm from './FillerForms/LLMForm';
import RAGForm from './FillerForms/RAGForm';
import CalcForm from './FillerForms/CalcForm';
import TableForm from './FillerForms/TableForm';
import DBForm from './FillerForms/DBForm';
import ImageForm from './FillerForms/ImageForm';

const FORM_MAP = {
  llm: LLMForm,
  rag: RAGForm,
  calc: CalcForm,
  table: TableForm,
  db: DBForm,
  image: ImageForm,
};

function ConfigPanel({ placeholder, fillings, onUpdate, onClose }) {
  if (!placeholder) {
    return (
      <div className="h-full flex flex-col items-center justify-center" style={{ color: '#4A4A4E' }}
      >
        <p className="text-xs" style={{ fontFamily: "'JetBrains Mono', monospace" }}
        >点击占位符或导航项</p
        >
        <p className="text-[11px] mt-1"
        >配置填充规则</p
        >
      </div
      >
    );
  }

  const config = fillings[placeholder] || { type: 'llm' };
  const type = config.type || 'llm';
  const FillerForm = FORM_MAP[type];

  const handleTypeChange = (newType) => {
    onUpdate(placeholder, { ...FILLER_TYPES[newType]?.defaultConfig });
  };

  const accentColor = FILLER_TYPES[type]?.color || '#4A4A4E';

  return (
    <div className="h-full flex flex-col"
    >
      <div className="flex items-center justify-between px-3 py-2 shrink-0" style={{ borderBottom: '1px solid #2A2A2E' }}
      >
        <div className="flex items-center gap-2"
        >
          <span
            className="w-2 h-2"
            style={{ backgroundColor: accentColor }}
          />
          <span className="text-xs font-medium" style={{ color: '#E8E6E1', fontFamily: "'JetBrains Mono', monospace" }}
          >{placeholder}</span
          >
        </div
        >
        <button
          onClick={onClose}
          className="p-1 transition-colors"
          style={{ color: '#6B6B70' }}
          onMouseEnter={(e) => e.currentTarget.style.color = '#E8E6E1'}
          onMouseLeave={(e) => e.currentTarget.style.color = '#6B6B70'}
        >
          <X size={13} />
        </button
        >
      </div
      >

      <div className="flex-1 overflow-y-auto px-3 py-3"
      >
        <div className="mb-4"
        >
          <label style={labelStyle}
          >填充类型</label
          >
          <select
            value={type}
            onChange={(e) => handleTypeChange(e.target.value)}
            className={inputBase}
            style={inputStyle}
            onFocus={(e) => e.currentTarget.style.borderColor = accentColor}
            onBlur={(e) => e.currentTarget.style.borderColor = '#2A2A2E'}
          >
            {Object.entries(FILLER_TYPES).map(([key, info]) => (
              <option key={key} value={key}
              >
                {info.label}
              </option
              >
            ))}
          </select
          >
          <p className="mt-1 text-[10px]" style={{ color: '#4A4A4E' }}
          >{FILLER_TYPES[type]?.description}</p
          >
        </div
        >

        {FillerForm && (
          <FillerForm
            config={config}
            onChange={(updates) => onUpdate(placeholder, updates)}
          />
        )}
      </div
      >
    </div
    >
  );
}

export default ConfigPanel;

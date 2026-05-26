import { labelStyle, inputBase, inputStyle } from '../configPanelStyles';
import { FILLER_TYPES } from '../../../utils/placeholderRegistry';

const accentColor = FILLER_TYPES.llm.color;

function LLMForm({ config, onChange }) {
  return (
    <div className="space-y-3">
      <div>
        <label style={labelStyle}>Prompt</label>
        <textarea
          value={config.prompt || ''}
          onChange={(e) => onChange({ prompt: e.target.value })}
          rows={4}
          className={`${inputBase} resize-y`}
          style={inputStyle}
          onFocus={(e) => e.currentTarget.style.borderColor = accentColor}
          onBlur={(e) => e.currentTarget.style.borderColor = '#2A2A2E'}
          placeholder="输入 LLM 提示词..."
        />
      </div>
      <div>
        <label style={labelStyle}>System Prompt</label>
        <input
          type="text"
          value={config.system_prompt || ''}
          onChange={(e) => onChange({ system_prompt: e.target.value })}
          className={inputBase}
          style={inputStyle}
          onFocus={(e) => e.currentTarget.style.borderColor = accentColor}
          onBlur={(e) => e.currentTarget.style.borderColor = '#2A2A2E'}
          placeholder="系统提示词（可选）"
        />
      </div>
      <div>
        <label style={labelStyle}>最大 Prompt 长度</label>
        <input
          type="number"
          value={config.max_prompt_length || 10000}
          onChange={(e) => onChange({ max_prompt_length: parseInt(e.target.value) || 10000 })}
          className={inputBase}
          style={inputStyle}
          onFocus={(e) => e.currentTarget.style.borderColor = accentColor}
          onBlur={(e) => e.currentTarget.style.borderColor = '#2A2A2E'}
        />
      </div>
    </div>
  );
}

export default LLMForm;

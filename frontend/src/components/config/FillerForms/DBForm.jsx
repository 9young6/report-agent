import { labelStyle, inputBase, inputStyle } from '../configPanelStyles';
import { FILLER_TYPES } from '../../../utils/placeholderRegistry';

const accentColor = FILLER_TYPES.db.color;

function DBForm({ config, onChange }) {
  return (
    <div className="space-y-3">
      <div>
        <label style={labelStyle}>连接字符串</label>
        <input
          type="text"
          value={config.connection_string || ''}
          onChange={(e) => onChange({ connection_string: e.target.value })}
          className={inputBase}
          style={inputStyle}
          onFocus={(e) => e.currentTarget.style.borderColor = accentColor}
          onBlur={(e) => e.currentTarget.style.borderColor = '#2A2A2E'}
          placeholder="例如: sqlite:///data.db 或 postgresql://..."
        />
      </div>
      <div>
        <label style={labelStyle}>SQL 查询（仅 SELECT）</label>
        <textarea
          value={config.query || ''}
          onChange={(e) => onChange({ query: e.target.value })}
          rows={4}
          className={`${inputBase} resize-y`}
          style={inputStyle}
          onFocus={(e) => e.currentTarget.style.borderColor = accentColor}
          onBlur={(e) => e.currentTarget.style.borderColor = '#2A2A2E'}
          placeholder="SELECT * FROM users WHERE ..."
        />
      </div>
      <div>
        <label style={labelStyle}>输出格式</label>
        <select
          value={config.output_format || 'markdown'}
          onChange={(e) => onChange({ output_format: e.target.value })}
          className={inputBase}
          style={inputStyle}
          onFocus={(e) => e.currentTarget.style.borderColor = accentColor}
          onBlur={(e) => e.currentTarget.style.borderColor = '#2A2A2E'}
        >
          <option value="markdown">Markdown 表格</option>
          <option value="json">JSON</option>
          <option value="text">纯文本</option>
        </select>
      </div>
    </div>
  );
}

export default DBForm;

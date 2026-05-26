import { labelStyle, inputBase, inputStyle } from '../configPanelStyles';
import { FILLER_TYPES } from '../../../utils/placeholderRegistry';

const accentColor = FILLER_TYPES.calc.color;

function CalcForm({ config, onChange }) {
  const sourceType = config.source_type || '';

  return (
    <div className="space-y-3">
      <div>
        <label style={labelStyle}>数据源类型</label>
        <select
          value={sourceType}
          onChange={(e) => onChange({ source_type: e.target.value, source: '', expression: '' })}
          className={inputBase}
          style={inputStyle}
          onFocus={(e) => e.currentTarget.style.borderColor = accentColor}
          onBlur={(e) => e.currentTarget.style.borderColor = '#2A2A2E'}
        >
          <option value="">纯表达式计算</option>
          <option value="csv">CSV 文件</option>
          <option value="excel">Excel 文件</option>
          <option value="sql">SQL 数据源</option>
        </select>
        <p className="text-[10px] mt-1" style={{ color: '#4A4A4E' }}>
          选择数据源后可用 df/DataFrame 变量
        </p>
      </div>

      {sourceType === 'csv' && (
        <div>
          <label style={labelStyle}>CSV 文件路径</label>
          <input
            type="text"
            value={config.source || ''}
            onChange={(e) => onChange({ source: e.target.value })}
            className={inputBase}
            style={inputStyle}
            onFocus={(e) => e.currentTarget.style.borderColor = accentColor}
            onBlur={(e) => e.currentTarget.style.borderColor = '#2A2A2E'}
            placeholder="data/finance.csv"
          />
        </div>
      )}

      {sourceType === 'excel' && (
        <div>
          <label style={labelStyle}>Excel 文件路径</label>
          <input
            type="text"
            value={config.source || ''}
            onChange={(e) => onChange({ source: e.target.value })}
            className={inputBase}
            style={inputStyle}
            onFocus={(e) => e.currentTarget.style.borderColor = accentColor}
            onBlur={(e) => e.currentTarget.style.borderColor = '#2A2A2E'}
            placeholder="data/finance.xlsx"
          />
        </div>
      )}

      {sourceType === 'sql' && (
        <>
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
              placeholder="sqlite:///data.db"
            />
          </div>
          <div>
            <label style={labelStyle}>SQL 查询</label>
            <textarea
              value={config.sql_query || ''}
              onChange={(e) => onChange({ sql_query: e.target.value })}
              rows={2}
              className={`${inputBase} resize-y`}
              style={inputStyle}
              onFocus={(e) => e.currentTarget.style.borderColor = accentColor}
              onBlur={(e) => e.currentTarget.style.borderColor = '#2A2A2E'}
              placeholder="SELECT * FROM table"
            />
          </div>
        </>
      )}

      <div>
        <label style={labelStyle}>表达式</label>
        <textarea
          value={config.expression || ''}
          onChange={(e) => onChange({ expression: e.target.value })}
          rows={3}
          className={`${inputBase} resize-y`}
          style={{ ...inputStyle, fontFamily: "'JetBrains Mono', monospace" }}
          onFocus={(e) => e.currentTarget.style.borderColor = accentColor}
          onBlur={(e) => e.currentTarget.style.borderColor = '#2A2A2E'}
          placeholder={sourceType ? "df['revenue'].sum()" : "2 + 3 * 4"}
        />
        <p className="text-[10px] mt-1" style={{ color: '#4A4A4E' }}>
          {sourceType
            ? '支持 pandas 表达式，变量名 df'
            : '支持 Python 数学运算，如 2+3、math.sqrt(16)'}
        </p>
      </div>
    </div>
  );
}

export default CalcForm;

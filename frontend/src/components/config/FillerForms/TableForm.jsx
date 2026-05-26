import { useState } from 'react';
import { labelStyle, inputBase, inputStyle } from '../configPanelStyles';
import { FILLER_TYPES } from '../../../utils/placeholderRegistry';

const accentColor = FILLER_TYPES.table.color;

function TableForm({ config, onChange }) {
  const [columnsInput, setColumnsInput] = useState(
    (config.columns || []).join(', ')
  );

  const sourceType = config.source_type || '';

  return (
    <div className="space-y-3">
      <div>
        <label style={labelStyle}>数据源类型</label>
        <select
          value={sourceType}
          onChange={(e) => onChange({ source_type: e.target.value, source: '', connection_string: '', sql_query: '' })}
          className={inputBase}
          style={inputStyle}
          onFocus={(e) => e.currentTarget.style.borderColor = accentColor}
          onBlur={(e) => e.currentTarget.style.borderColor = '#2A2A2E'}
        >
          <option value="">请选择...</option>
          <option value="csv">CSV 文件</option>
          <option value="excel">Excel 文件</option>
          <option value="sql">SQL 查询</option>
        </select>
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
          <p className="text-[10px] mt-1" style={{ color: '#4A4A4E' }}>
            支持绝对路径或相对于工作目录的相对路径
          </p>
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
          <p className="text-[10px] mt-1" style={{ color: '#4A4A4E' }}>
            支持 .xlsx / .xls 格式
          </p>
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
              rows={3}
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
        <label style={labelStyle}>列名筛选（可选，逗号分隔）</label>
        <input
          type="text"
          value={columnsInput}
          onChange={(e) => {
            setColumnsInput(e.target.value);
            const cols = e.target.value.split(',').map(c => c.trim()).filter(Boolean);
            onChange({ columns: cols.length > 0 ? cols : undefined });
          }}
          className={inputBase}
          style={inputStyle}
          onFocus={(e) => e.currentTarget.style.borderColor = accentColor}
          onBlur={(e) => e.currentTarget.style.borderColor = '#2A2A2E'}
          placeholder="year, revenue, profit"
        />
      </div>

      <div>
        <label style={labelStyle}>最大行数</label>
        <input
          type="number"
          value={config.max_rows || 100}
          onChange={(e) => onChange({ max_rows: parseInt(e.target.value) || 100 })}
          className={inputBase}
          style={inputStyle}
          onFocus={(e) => e.currentTarget.style.borderColor = accentColor}
          onBlur={(e) => e.currentTarget.style.borderColor = '#2A2A2E'}
        />
      </div>
    </div>
  );
}

export default TableForm;

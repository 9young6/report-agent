import { X } from 'lucide-react';
import { useWorkbench } from '../../context/WorkbenchContext';

const FILLER_TYPES = [
  { value: 'llm', label: 'LLM 文本生成' },
  { value: 'rag', label: 'RAG 检索增强' },
  { value: 'calc', label: '计算表达式' },
  { value: 'table', label: '数据表格' },
  { value: 'db', label: '数据库查询' },
  { value: 'image', label: '图表渲染' },
];

export default function FillingPanel() {
  const { state, dispatch } = useWorkbench();
  const selected = state.ui.selectedPlaceholder;
  const filling = state.template.fillings?.[selected] || {};

  const updateFilling = (key, value) => {
    dispatch({
      type: 'SET_TEMPLATE',
      payload: {
        fillings: {
          ...state.template.fillings,
          [selected]: { ...filling, [key]: value },
        },
      },
    });
  };

  if (!selected) {
    return (
      <aside
        className="w-80 shrink-0 flex flex-col items-center justify-center"
        style={{ borderLeft: '1px solid var(--border)', background: 'var(--surface)' }}
      >
        <p className="text-sm" style={{ color: 'var(--text-muted)' }}>
          点击编辑器中的占位符进行配置
        </p>
      </aside>
    );
  }

  return (
    <aside
      className="w-80 shrink-0 overflow-y-auto"
      style={{ borderLeft: '1px solid var(--border)', background: 'var(--surface)' }}
    >
      <div className="flex items-center justify-between p-4" style={{ borderBottom: '1px solid var(--border)' }}>
        <h3 className="text-sm font-medium" style={{ color: 'var(--text)' }}>{selected}</h3>
        <button onClick={() => dispatch({ type: 'SET_PANEL', payload: null })} style={{ color: 'var(--text-muted)' }}>
          <X size={16} />
        </button>
      </div>
      <div className="p-4 space-y-4">
        <div>
          <label className="block text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>填充类型</label>
          <select
            value={filling.type || ''}
            onChange={(e) => updateFilling('type', e.target.value)}
            className="w-full px-3 py-2 rounded-md text-sm"
            style={{ border: '1px solid var(--border)', background: 'var(--surface)' }}
          >
            <option value="">选择类型...</option>
            {FILLER_TYPES.map(t => (
              <option key={t.value} value={t.value}>{t.label}</option>
            ))}
          </select>
        </div>

        {filling.type === 'llm' && (
          <>
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>Prompt</label>
              <textarea
                value={filling.prompt || ''}
                onChange={(e) => updateFilling('prompt', e.target.value)}
                rows={5}
                className="w-full px-3 py-2 rounded-md text-sm"
                style={{ border: '1px solid var(--border)', fontFamily: 'var(--font-mono)', fontSize: '13px', resize: 'vertical' }}
              />
            </div>
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>System Prompt</label>
              <textarea
                value={filling.system_prompt || ''}
                onChange={(e) => updateFilling('system_prompt', e.target.value)}
                rows={3}
                className="w-full px-3 py-2 rounded-md text-sm"
                style={{ border: '1px solid var(--border)', fontFamily: 'var(--font-mono)', fontSize: '13px', resize: 'vertical' }}
              />
            </div>
          </>
        )}

        {filling.type === 'rag' && (
          <>
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>查询</label>
              <textarea
                value={filling.query || ''}
                onChange={(e) => updateFilling('query', e.target.value)}
                rows={3}
                className="w-full px-3 py-2 rounded-md text-sm"
                style={{ border: '1px solid var(--border)', resize: 'vertical' }}
              />
            </div>
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>Dataset ID</label>
              <input
                value={filling.dataset_id || ''}
                onChange={(e) => updateFilling('dataset_id', e.target.value)}
                className="w-full px-3 py-2 rounded-md text-sm"
                style={{ border: '1px solid var(--border)' }}
              />
            </div>
          </>
        )}

        {filling.type === 'calc' && (
          <>
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>数据源</label>
              <input
                value={filling.source || ''}
                onChange={(e) => updateFilling('source', e.target.value)}
                placeholder="data.csv 或 {% upstream %}"
                className="w-full px-3 py-2 rounded-md text-sm"
                style={{ border: '1px solid var(--border)' }}
              />
            </div>
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>表达式</label>
              <input
                value={filling.expression || ''}
                onChange={(e) => updateFilling('expression', e.target.value)}
                placeholder="df['amount'].sum()"
                className="w-full px-3 py-2 rounded-md text-sm"
                style={{ border: '1px solid var(--border)', fontFamily: 'var(--font-mono)', fontSize: '13px' }}
              />
            </div>
          </>
        )}

        {filling.type === 'table' && (
          <>
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>数据源</label>
              <input
                value={filling.source || ''}
                onChange={(e) => updateFilling('source', e.target.value)}
                placeholder="data.csv 或 {% upstream %}"
                className="w-full px-3 py-2 rounded-md text-sm"
                style={{ border: '1px solid var(--border)' }}
              />
            </div>
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>筛选列（逗号分隔）</label>
              <input
                value={Array.isArray(filling.columns) ? filling.columns.join(', ') : (filling.columns || '')}
                onChange={(e) => updateFilling('columns', e.target.value.split(',').map(s => s.trim()).filter(Boolean))}
                placeholder="name, score, date"
                className="w-full px-3 py-2 rounded-md text-sm"
                style={{ border: '1px solid var(--border)' }}
              />
            </div>
          </>
        )}

        {filling.type === 'db' && (
          <>
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>连接字符串</label>
              <input
                value={filling.connection_string || ''}
                onChange={(e) => updateFilling('connection_string', e.target.value)}
                placeholder="sqlite:///data.db"
                className="w-full px-3 py-2 rounded-md text-sm"
                style={{ border: '1px solid var(--border)', fontFamily: 'var(--font-mono)', fontSize: '13px' }}
              />
            </div>
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>SQL 查询</label>
              <textarea
                value={filling.query || ''}
                onChange={(e) => updateFilling('query', e.target.value)}
                rows={3}
                placeholder="SELECT * FROM table LIMIT 10"
                className="w-full px-3 py-2 rounded-md text-sm"
                style={{ border: '1px solid var(--border)', fontFamily: 'var(--font-mono)', fontSize: '13px', resize: 'vertical' }}
              />
            </div>
          </>
        )}

        {filling.type === 'image' && (
          <>
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>图表类型</label>
              <select
                value={filling.plot_type || 'line'}
                onChange={(e) => updateFilling('plot_type', e.target.value)}
                className="w-full px-3 py-2 rounded-md text-sm"
                style={{ border: '1px solid var(--border)' }}
              >
                <option value="line">折线图</option>
                <option value="bar">柱状图</option>
                <option value="pie">饼图</option>
                <option value="scatter">散点图</option>
              </select>
            </div>
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>数据源</label>
              <input
                value={filling.source || ''}
                onChange={(e) => updateFilling('source', e.target.value)}
                placeholder="data.csv"
                className="w-full px-3 py-2 rounded-md text-sm"
                style={{ border: '1px solid var(--border)' }}
              />
            </div>
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>图表标题</label>
              <input
                value={filling.title || ''}
                onChange={(e) => updateFilling('title', e.target.value)}
                className="w-full px-3 py-2 rounded-md text-sm"
                style={{ border: '1px solid var(--border)' }}
              />
            </div>
          </>
        )}
      </div>
    </aside>
  );
}

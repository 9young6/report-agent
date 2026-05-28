import { Menu, Upload, History, Settings, Save } from 'lucide-react';
import { useWorkbench } from '../../context/WorkbenchContext';
import { useTemplates } from '../../hooks/useTemplates';

export default function Header() {
  const { state, dispatch } = useWorkbench();
  const { saveTemplate } = useTemplates();

  return (
    <header
      className="flex items-center justify-between px-4 h-12 shrink-0"
      style={{ borderBottom: '1px solid var(--border)', background: 'var(--surface)' }}
    >
      <div className="flex items-center gap-3">
        <button
          onClick={() => dispatch({ type: 'TOGGLE_SIDEBAR' })}
          className="p-1.5 rounded-md hover:opacity-80"
          style={{ color: 'var(--text-secondary)' }}
          title="模板库"
        >
          <Menu size={18} />
        </button>
        <span className="text-sm font-medium" style={{ color: 'var(--text)', fontFamily: 'var(--font-ui)' }}>
          Report Agent
        </span>
        {state.template.dirty && (
          <button
            onClick={saveTemplate}
            className="flex items-center gap-1 px-2 py-1 rounded text-xs"
            style={{ color: 'var(--accent)' }}
          >
            <Save size={12} /> 保存
          </button>
        )}
      </div>
      <div className="flex items-center gap-2">
        <button
          onClick={() => dispatch({ type: 'TOGGLE_IMPORT_DIALOG' })}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-md text-sm font-medium"
          style={{ background: 'var(--accent)', color: '#fff' }}
        >
          <Upload size={14} />
          导入文件
        </button>
        <button
          onClick={() => dispatch({ type: 'SET_PANEL', payload: state.ui.panel === 'runs' ? null : 'runs' })}
          className="p-1.5 rounded-md hover:opacity-80"
          style={{ color: state.ui.panel === 'runs' ? 'var(--accent)' : 'var(--text-secondary)' }}
          title="运行记录"
        >
          <History size={18} />
        </button>
        <button
          onClick={() => dispatch({ type: 'SET_PANEL', payload: state.ui.panel === 'settings' ? null : 'settings' })}
          className="p-1.5 rounded-md hover:opacity-80"
          style={{ color: state.ui.panel === 'settings' ? 'var(--accent)' : 'var(--text-secondary)' }}
          title="设置"
        >
          <Settings size={18} />
        </button>
      </div>
    </header>
  );
}

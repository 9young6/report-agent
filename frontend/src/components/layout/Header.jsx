import { Menu, Upload, History, Settings, Save, Wand2 } from 'lucide-react';
import { useWorkbench } from '../../hooks/useWorkbench';
import { useTemplates } from '../../hooks/useTemplates';

function quickFillPlaceholders(content, existingFillings) {
  const regex = /\{%\s*(\w+)(?:\s+[^}]*)?\s*%\}/g;
  const newFillings = { ...existingFillings };
  let match;
  let count = 0;
  while ((match = regex.exec(content)) !== null) {
    const name = match[1];
    if (!newFillings[name] || !newFillings[name].type) {
      newFillings[name] = {
        type: 'llm',
        prompt: `请根据上下文，撰写关于"${name}"的内容。要求：语言正式、数据准确、符合政府工作报告风格，篇幅200-300字。`,
      };
      count++;
    }
  }
  return { newFillings, count };
}

export default function Header() {
  const { state, dispatch, addToast } = useWorkbench();
  const { saveTemplate } = useTemplates();

  const handleQuickFill = () => {
    const { newFillings, count } = quickFillPlaceholders(
      state.template.content,
      state.template.fillings || {}
    );
    if (count === 0) {
      addToast('所有占位符已配置');
      return;
    }
    dispatch({ type: 'SET_TEMPLATE', payload: { fillings: newFillings } });
    addToast(`已自动填充 ${count} 个占位符`);
  };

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
          onClick={handleQuickFill}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-md text-sm font-medium"
          style={{ border: '1px solid var(--border)', color: 'var(--text-secondary)' }}
          title="自动为未配置的占位符填充默认 LLM 配置"
        >
          <Wand2 size={14} />
          一键填充
        </button>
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

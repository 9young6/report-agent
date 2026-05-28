import { useState } from 'react';
import { X, Plus, Search, Trash2 } from 'lucide-react';
import { useWorkbench } from '../../context/WorkbenchContext';
import { useTemplates } from '../../hooks/useTemplates';

export default function TemplateSidebar() {
  const { dispatch } = useWorkbench();
  const { templates, loadTemplate, deleteTemplate, newTemplate } = useTemplates();
  const [search, setSearch] = useState('');

  const filtered = templates.filter(t =>
    (t.name || '').toLowerCase().includes(search.toLowerCase())
  );

  return (
    <aside
      className="shrink-0 overflow-y-auto"
      style={{
        width: 'var(--sidebar-width)',
        borderRight: '1px solid var(--border)',
        background: 'var(--surface)',
      }}
    >
      <div className="flex items-center justify-between p-3" style={{ borderBottom: '1px solid var(--border)' }}>
        <span className="text-sm font-medium" style={{ color: 'var(--text)' }}>模板库</span>
        <button onClick={() => dispatch({ type: 'TOGGLE_SIDEBAR' })} style={{ color: 'var(--text-muted)' }}>
          <X size={16} />
        </button>
      </div>
      <div className="p-2">
        <div className="relative">
          <Search size={14} className="absolute left-2.5 top-2.5" style={{ color: 'var(--text-muted)' }} />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="搜索模板..."
            className="w-full pl-8 pr-3 py-2 rounded-md text-sm"
            style={{ border: '1px solid var(--border)', background: 'var(--surface)' }}
          />
        </div>
      </div>
      <div className="px-2 pb-2">
        <button
          onClick={() => { newTemplate(); dispatch({ type: 'TOGGLE_SIDEBAR' }); }}
          className="w-full flex items-center gap-2 px-3 py-2 rounded-md text-sm hover:opacity-80"
          style={{ color: 'var(--accent)' }}
        >
          <Plus size={14} /> 新建空白模板
        </button>
      </div>
      <div className="px-2">
        {filtered.map(t => (
          <div
            key={t.id}
            className="group flex items-center justify-between px-3 py-2 rounded-md hover:opacity-80 mb-0.5 cursor-pointer"
            style={{ background: 'transparent' }}
            onClick={() => { loadTemplate(t.id); dispatch({ type: 'TOGGLE_SIDEBAR' }); }}
          >
            <div className="min-w-0">
              <div className="text-sm font-medium truncate" style={{ color: 'var(--text)' }}>{t.name}</div>
              <div className="text-xs" style={{ color: 'var(--text-muted)' }}>
                {(t.updated_at || '').slice(0, 10)}
              </div>
            </div>
            <button
              onClick={(e) => { e.stopPropagation(); deleteTemplate(t.id); }}
              className="opacity-0 group-hover:opacity-100 p-1 rounded hover:opacity-80"
              style={{ color: 'var(--text-muted)' }}
            >
              <Trash2 size={14} />
            </button>
          </div>
        ))}
        {filtered.length === 0 && (
          <p className="text-sm text-center py-6" style={{ color: 'var(--text-muted)' }}>
            {search ? '没有匹配的模板' : '暂无保存的模板'}
          </p>
        )}
      </div>
    </aside>
  );
}

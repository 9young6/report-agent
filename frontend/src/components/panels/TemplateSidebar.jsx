import { useState } from 'react';
import { Plus, Search, Trash2, X } from 'lucide-react';
import { useWorkbench } from '../../hooks/useWorkbench';
import { useTemplates } from '../../hooks/useTemplates';

export default function TemplateSidebar() {
  const { dispatch } = useWorkbench();
  const { templates, loadTemplate, deleteTemplate, newTemplate } = useTemplates();
  const [search, setSearch] = useState('');

  const filtered = templates.filter((item) =>
    (item.name || '').toLowerCase().includes(search.toLowerCase()),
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
        <span className="text-sm font-medium" style={{ color: 'var(--text)' }}>模板列表</span>
        <button
          type="button"
          onClick={() => dispatch({ type: 'TOGGLE_SIDEBAR' })}
          style={{ color: 'var(--text-muted)' }}
        >
          <X size={16} />
        </button>
      </div>

      <div className="p-2">
        <div className="relative">
          <Search size={14} className="absolute left-2.5 top-2.5" style={{ color: 'var(--text-muted)' }} />
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="搜索模板"
            className="w-full pl-8 pr-3 py-2 rounded-md text-sm"
            style={{ border: '1px solid var(--border)', background: 'var(--surface)' }}
          />
        </div>
      </div>

      <div className="px-2 pb-2">
        <button
          type="button"
          onClick={() => {
            newTemplate();
            dispatch({ type: 'TOGGLE_SIDEBAR' });
          }}
          className="w-full flex items-center gap-2 px-3 py-2 rounded-md text-sm"
          style={{ color: 'var(--accent)' }}
        >
          <Plus size={14} />
          新建空白模板
        </button>
      </div>

      <div className="px-2">
        {filtered.map((item) => (
          <div
            key={item.id}
            className="group flex items-center justify-between gap-3 px-3 py-2 rounded-md mb-1"
            style={{ background: 'transparent' }}
          >
            <button
              type="button"
              className="min-w-0 flex-1 text-left"
              onClick={() => {
                loadTemplate(item.id);
                dispatch({ type: 'TOGGLE_SIDEBAR' });
              }}
            >
              <div className="text-sm font-medium truncate" style={{ color: 'var(--text)' }}>{item.name}</div>
              <div className="text-xs" style={{ color: 'var(--text-muted)' }}>
                {(item.updated_at || '').slice(0, 10)}
              </div>
            </button>
            <button
              type="button"
              onClick={() => deleteTemplate(item.id)}
              className="opacity-0 group-hover:opacity-100 p-1 rounded"
              style={{ color: 'var(--text-muted)' }}
            >
              <Trash2 size={14} />
            </button>
          </div>
        ))}

        {filtered.length === 0 && (
          <p className="text-sm text-center py-6" style={{ color: 'var(--text-muted)' }}>
            {search ? '没有匹配的模板。' : '暂无已保存模板。'}
          </p>
        )}
      </div>
    </aside>
  );
}

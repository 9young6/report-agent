import { X } from 'lucide-react';
import { useWorkbench } from '../../context/WorkbenchContext';
import { useSettings } from '../../hooks/useSettings';

export default function SettingsPanel() {
  const { dispatch } = useWorkbench();
  const { settings, updateSettings } = useSettings();

  const update = (section, key, value) => {
    updateSettings({ [section]: { ...settings[section], [key]: value } });
  };

  return (
    <aside
      className="shrink-0 overflow-y-auto"
      style={{
        width: 'var(--settings-width)',
        borderLeft: '1px solid var(--border)',
        background: 'var(--surface)',
      }}
    >
      <div className="flex items-center justify-between p-4" style={{ borderBottom: '1px solid var(--border)' }}>
        <h3 className="text-sm font-medium" style={{ color: 'var(--text)' }}>设置</h3>
        <button onClick={() => dispatch({ type: 'SET_PANEL', payload: null })} style={{ color: 'var(--text-muted)' }}>
          <X size={16} />
        </button>
      </div>
      <div className="p-4 space-y-6">
        <section>
          <h4 className="text-xs font-medium mb-3 uppercase tracking-wider" style={{ color: 'var(--text-muted)' }}>LLM</h4>
          <div className="space-y-3">
            <Field label="Endpoint" value={settings.llm?.endpoint || ''} onChange={(v) => update('llm', 'endpoint', v)} />
            <Field label="API Key" value={settings.llm?.api_key || ''} onChange={(v) => update('llm', 'api_key', v)} type="password" />
            <Field label="Model" value={settings.llm?.model || ''} onChange={(v) => update('llm', 'model', v)} />
          </div>
        </section>
        <section>
          <h4 className="text-xs font-medium mb-3 uppercase tracking-wider" style={{ color: 'var(--text-muted)' }}>RAGFlow</h4>
          <div className="space-y-3">
            <Field label="Endpoint" value={settings.ragflow?.endpoint || ''} onChange={(v) => update('ragflow', 'endpoint', v)} />
            <Field label="API Key" value={settings.ragflow?.api_key || ''} onChange={(v) => update('ragflow', 'api_key', v)} type="password" />
          </div>
        </section>
        <section>
          <h4 className="text-xs font-medium mb-3 uppercase tracking-wider" style={{ color: 'var(--text-muted)' }}>输出</h4>
          <div className="space-y-3">
            <Field label="输出目录" value={settings.output?.output_dir || ''} onChange={(v) => update('output', 'output_dir', v)} />
            <Field label="字体" value={settings.output?.font_name || 'SimSun'} onChange={(v) => update('output', 'font_name', v)} />
          </div>
        </section>
        <section>
          <h4 className="text-xs font-medium mb-3 uppercase tracking-wider" style={{ color: 'var(--text-muted)' }}>模式</h4>
          <label className="flex items-center gap-2 text-sm cursor-pointer" style={{ color: 'var(--text)' }}>
            <input
              type="checkbox"
              checked={settings.mock_mode || false}
              onChange={(e) => updateSettings({ mock_mode: e.target.checked })}
              className="rounded"
            />
            Mock 模式（不调用外部服务）
          </label>
        </section>
      </div>
    </aside>
  );
}

function Field({ label, value, onChange, type = 'text' }) {
  return (
    <div>
      <label className="block text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>{label}</label>
      <input
        type={type}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="w-full px-3 py-1.5 rounded-md text-sm"
        style={{ border: '1px solid var(--border)', background: 'var(--surface)' }}
      />
    </div>
  );
}

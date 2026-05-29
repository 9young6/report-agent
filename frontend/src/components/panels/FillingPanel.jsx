import { X, Sparkles } from 'lucide-react';
import { useWorkbench } from '../../hooks/useWorkbench';
import { useAnalyze } from '../../hooks/useAnalyze';
import { applyAllSuggestions, applySuggestion } from '../../workbench/workflow';

const FILLER_TYPES = [
  { value: 'llm', label: 'LLM' },
  { value: 'rag', label: 'RAG' },
  { value: 'calc', label: 'Calc' },
  { value: 'table', label: 'Table' },
  { value: 'db', label: 'DB' },
  { value: 'image', label: 'Image' },
];

export default function FillingPanel() {
  const { state, dispatch } = useWorkbench();
  const { analyzeSuggestions, analyzing } = useAnalyze();
  const selected = state.ui.selectedPlaceholder;
  const filling = state.template.fillings?.[selected] || {};
  const suggestions = state.ui.aiSuggestions || [];
  const ignoredIds = new Set(state.ui.ignoredSuggestionIds || []);
  const visibleSuggestions = suggestions.filter((item) => !ignoredIds.has(item.id));
  const validationResult = state.ui.validationResult;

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
        {validationResult && (
          <div className="rounded-md p-3 text-xs" style={{ border: '1px solid var(--border)', color: 'var(--text-muted)' }}>
            <div className="font-medium" style={{ color: 'var(--text)' }}>最近一次校验</div>
            <div className="mt-1">
              {validationResult.ok ? '通过' : '存在问题'}
            </div>
          </div>
        )}

        <button
          type="button"
          className="w-full px-3 py-2 rounded-md text-sm border inline-flex items-center justify-center gap-2"
          style={{ borderColor: 'var(--border)', background: 'var(--surface)' }}
          onClick={() => analyzeSuggestions(state.template.content, state.settings)}
          disabled={analyzing}
        >
          <Sparkles size={14} />
          {analyzing ? '加载中...' : '加载 AI 建议'}
        </button>

        {visibleSuggestions.length > 0 && (
          <div className="space-y-2">
            <div className="flex items-center justify-between text-xs" style={{ color: 'var(--text-muted)' }}>
              <span>AI 建议</span>
              <button
                type="button"
                className="hover:opacity-80"
                onClick={() => {
                  const applied = applyAllSuggestions({
                    markdown: state.template.content,
                    fillings: state.template.fillings,
                    suggestions,
                    ignoredIds,
                  });
                  dispatch({
                    type: 'SET_TEMPLATE',
                    payload: {
                      content: applied.markdown,
                      fillings: applied.fillings,
                    },
                  });
                  dispatch({ type: 'RESET_AI_SUGGESTIONS' });
                }}
                style={{ color: 'var(--accent)' }}
              >
                全部接受
              </button>
            </div>
            {visibleSuggestions.map((suggestion) => (
              <div key={suggestion.id} className="rounded-md p-3 text-sm" style={{ border: '1px solid var(--border)' }}>
                <div className="font-medium" style={{ color: 'var(--text)' }}>{suggestion.name}</div>
                <p className="mt-1 text-xs leading-5" style={{ color: 'var(--text-muted)' }}>{suggestion.reason || suggestion.excerpt}</p>
                <div className="mt-2 flex gap-2">
                  <button
                    type="button"
                    className="px-2 py-1 rounded text-xs"
                    style={{ background: 'var(--accent)', color: '#fff' }}
                    onClick={() => {
                      const applied = applySuggestion(
                        state.template.content,
                        state.template.fillings,
                        suggestion,
                      );
                      dispatch({
                        type: 'SET_TEMPLATE',
                        payload: {
                          content: applied.markdown,
                          fillings: applied.fillings,
                        },
                      });
                      dispatch({ type: 'RESET_AI_SUGGESTIONS' });
                    }}
                  >
                    接受
                  </button>
                  <button
                    type="button"
                    className="px-2 py-1 rounded text-xs"
                    style={{ border: '1px solid var(--border)', color: 'var(--text-secondary)' }}
                    onClick={() => dispatch({ type: 'IGNORE_AI_SUGGESTION', payload: suggestion.id })}
                  >
                    忽略
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}

        <div>
          <label className="block text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>类型</label>
          <select
            value={filling.type || ''}
            onChange={(e) => updateFilling('type', e.target.value)}
            className="w-full px-3 py-2 rounded-md text-sm"
            style={{ border: '1px solid var(--border)', background: 'var(--surface)' }}
          >
            <option value="">选择类型...</option>
            {FILLER_TYPES.map((t) => (
              <option key={t.value} value={t.value}>{t.label}</option>
            ))}
          </select>
        </div>

        {filling.type === 'llm' && (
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
        )}

        {filling.type === 'rag' && (
          <div className="space-y-3">
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>Query</label>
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
          </div>
        )}

        {filling.type === 'calc' && (
          <div className="space-y-3">
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>Source</label>
              <input
                value={filling.source || ''}
                onChange={(e) => updateFilling('source', e.target.value)}
                className="w-full px-3 py-2 rounded-md text-sm"
                style={{ border: '1px solid var(--border)' }}
              />
            </div>
            <div>
              <label className="block text-xs mb-1" style={{ color: 'var(--text-secondary)' }}>Expression</label>
              <input
                value={filling.expression || ''}
                onChange={(e) => updateFilling('expression', e.target.value)}
                className="w-full px-3 py-2 rounded-md text-sm"
                style={{ border: '1px solid var(--border)', fontFamily: 'var(--font-mono)', fontSize: '13px' }}
              />
            </div>
          </div>
        )}
      </div>
    </aside>
  );
}

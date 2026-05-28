import { useEffect } from 'react';
import { X, RotateCw } from 'lucide-react';
import { useWorkbench } from '../../context/WorkbenchContext';
import { useRuns } from '../../hooks/useRuns';
import { api } from '../../api/client';

const STATUS_DOT = {
  running: '#60A5FA',
  succeeded: 'var(--success)',
  failed: 'var(--error)',
};

export default function RunHistoryDrawer() {
  const { dispatch, addToast } = useWorkbench();
  const { runs, refreshRuns } = useRuns();

  useEffect(() => { refreshRuns(); }, [refreshRuns]);

  const handleRetry = async (runId) => {
    try {
      await api.retryRun(runId);
      await refreshRuns();
      addToast('重试已启动');
    } catch (err) {
      addToast('重试失败', 'error');
    }
  };

  return (
    <aside
      className="shrink-0 overflow-y-auto"
      style={{
        width: 'var(--panel-width)',
        borderLeft: '1px solid var(--border)',
        background: 'var(--surface)',
      }}
    >
      <div className="flex items-center justify-between p-4" style={{ borderBottom: '1px solid var(--border)' }}>
        <h3 className="text-sm font-medium" style={{ color: 'var(--text)' }}>运行记录</h3>
        <button onClick={() => dispatch({ type: 'SET_PANEL', payload: null })} style={{ color: 'var(--text-muted)' }}>
          <X size={16} />
        </button>
      </div>
      <div className="p-2">
        {(runs.list || []).map(run => (
          <div
            key={run.id}
            className="group px-3 py-2.5 rounded-md mb-0.5 cursor-pointer hover:opacity-80"
            onClick={() => dispatch({ type: 'SET_CURRENT_RUN', payload: run })}
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 min-w-0">
                <span
                  className="w-2 h-2 rounded-full shrink-0"
                  style={{ background: STATUS_DOT[run.status] || '#D1D5DB' }}
                />
                <span className="text-sm font-medium truncate" style={{ color: 'var(--text)' }}>
                  {run.template_name || `Run #${run.id}`}
                </span>
              </div>
              {run.status === 'failed' && (
                <button
                  onClick={(e) => { e.stopPropagation(); handleRetry(run.id); }}
                  className="opacity-0 group-hover:opacity-100 p-1 rounded"
                  style={{ color: 'var(--text-muted)' }}
                  title="重试"
                >
                  <RotateCw size={14} />
                </button>
              )}
            </div>
            <div className="text-xs mt-0.5 ml-4" style={{ color: 'var(--text-muted)' }}>
              {run.mode === 'dry_run' ? '试运行' : '生成'} · {(run.started_at || '').slice(0, 16)}
            </div>
          </div>
        ))}
        {(!runs.list || runs.list.length === 0) && (
          <p className="text-sm text-center py-8" style={{ color: 'var(--text-muted)' }}>
            暂无运行记录
          </p>
        )}
      </div>
    </aside>
  );
}

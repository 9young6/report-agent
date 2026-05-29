import { Play, Download, Loader, Eye } from 'lucide-react';
import { useWorkbench } from '../../hooks/useWorkbench';
import { useRuns } from '../../hooks/useRuns';
import { api } from '../../api/client';

export default function BottomBar({ previewLabel, onValidate, validating = false }) {
  const { state, dispatch } = useWorkbench();
  const { running, executeRun } = useRuns();
  const currentRun = state.runs.current;

  return (
    <div
      className="flex items-center justify-between px-4 h-10 shrink-0"
      style={{ borderTop: '1px solid var(--border)', background: 'var(--surface)' }}
    >
      <div className="flex items-center gap-2">
        <button
          onClick={() => executeRun('dry_run')}
          disabled={running}
          className="flex items-center gap-1.5 px-3 py-1 rounded text-xs font-medium"
          style={{ border: '1px solid var(--border)', color: 'var(--text-secondary)', opacity: running ? 0.5 : 1 }}
        >
          {running ? <Loader size={12} className="animate-spin" /> : <Play size={12} />}
          试运行
        </button>
        <button
          onClick={() => onValidate?.()}
          disabled={running || validating}
          className="flex items-center gap-1.5 px-3 py-1 rounded text-xs font-medium"
          style={{ border: '1px solid var(--border)', color: 'var(--text-secondary)', opacity: running || validating ? 0.5 : 1 }}
        >
          {validating ? <Loader size={12} className="animate-spin" /> : <Eye size={12} />}
          校验
        </button>
        <button
          onClick={async () => {
            await onValidate?.();
            await executeRun('generate');
          }}
          disabled={running || validating}
          className="flex items-center gap-1.5 px-3 py-1 rounded text-xs font-medium"
          style={{ background: 'var(--accent)', color: '#fff', opacity: running || validating ? 0.5 : 1 }}
        >
          {running ? <Loader size={12} className="animate-spin" /> : <Download size={12} />}
          生成 DOCX
        </button>
        <button
          onClick={() => dispatch({ type: 'TOGGLE_PREVIEW' })}
          className="flex items-center gap-1 px-2 py-1 rounded text-xs"
          style={{ color: state.ui.preview ? 'var(--accent)' : 'var(--text-muted)' }}
        >
          <Eye size={12} /> 预览
        </button>
      </div>
      <div className="flex items-center gap-3 text-xs" style={{ color: 'var(--text-muted)' }}>
        <span>{previewLabel}</span>
        {running && <span className="flex items-center gap-1"><Loader size={12} className="animate-spin" /> 运行中...</span>}
        {!running && currentRun?.status === 'succeeded' && currentRun?.output_relpath && (
          <a
            href={api.downloadUrl(currentRun.output_relpath)}
            className="flex items-center gap-1"
            style={{ color: 'var(--accent)', textDecoration: 'none' }}
          >
            <Download size={12} /> 下载报告
          </a>
        )}
        {!running && currentRun?.status === 'failed' && (
          <span style={{ color: 'var(--error)' }}>
            失败: {(currentRun.error_summary || '未知错误').slice(0, 60)}
          </span>
        )}
        {!running && !currentRun && <span>就绪</span>}
      </div>
    </div>
  );
}

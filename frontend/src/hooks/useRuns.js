import { useCallback, useState } from 'react';
import { api } from '../api/client';
import { useWorkbench } from './useWorkbench';

export function useRuns() {
  const { state, dispatch, addToast } = useWorkbench();
  const [running, setRunning] = useState(false);

  const refreshRuns = useCallback(async () => {
    try {
      const runs = await api.listRuns();
      dispatch({ type: 'SET_RUNS', payload: runs });
    } catch (err) {
      console.error('Failed to load runs:', err);
    }
  }, [dispatch]);

  const executeRun = useCallback(async (mode = 'dry_run') => {
    const { template } = state;
    if (!template.content.trim()) {
      addToast('请先编写模板内容', 'error');
      return null;
    }
    setRunning(true);
    try {
      // Don't send mock_mode — the backend reads it from settings store
      const result = await api.createRun({
        mode,
        template: {
          name: template.name || 'Untitled',
          markdown_source: template.content,
          fillings: template.fillings,
        },
      });
      dispatch({ type: 'SET_CURRENT_RUN', payload: result });
      await refreshRuns();
      if (result.status === 'succeeded') {
        addToast(mode === 'dry_run' ? '试运行完成' : '报告已生成');
      } else if (result.status === 'failed') {
        addToast('运行失败: ' + (result.error_summary || '未知错误'), 'error');
      }
      return result;
    } catch (err) {
      addToast('运行失败: ' + (err.message || '未知错误'), 'error');
      return null;
    } finally {
      setRunning(false);
    }
  }, [state, dispatch, addToast, refreshRuns]);

  return { runs: state.runs, running, executeRun, refreshRuns };
}

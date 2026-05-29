import { useCallback, useState } from 'react';
import { api } from '../api/client';
import { useWorkbench } from './useWorkbench';

export function useRuns() {
  const { state, dispatch, addToast } = useWorkbench();
  const [running, setRunning] = useState(false);

  const refreshRuns = useCallback(async () => {
    try {
      dispatch({ type: 'SET_RUNS', payload: await api.listRuns() });
    } catch (err) {
      console.error('Failed to load runs:', err);
    }
  }, [dispatch]);

  const executeDraftRun = useCallback(async () => {
    const { template } = state;
    if (!template.content.trim()) {
      addToast('请先填写模板内容。', 'error');
      return null;
    }
    setRunning(true);
    try {
      const result = await api.createRun({
        mode: 'dry_run',
        template: {
          name: template.name || '未命名模板',
          markdown_source: template.content,
          fillings: template.fillings || {},
        },
      });
      dispatch({ type: 'SET_CURRENT_RUN', payload: result });
      dispatch({ type: 'SET_PREVIEW_SOURCE', payload: 'run' });
      await refreshRuns();
      if (result.status === 'succeeded') {
        addToast('试运行完成。', 'success');
      } else {
        addToast(`试运行失败：${result.error_summary || '未知错误'}`, 'error');
      }
      return result;
    } catch (err) {
      addToast(`试运行失败：${err.message || '未知错误'}`, 'error');
      return null;
    } finally {
      setRunning(false);
    }
  }, [addToast, dispatch, refreshRuns, state]);

  const executeGenerateRun = useCallback(async (templateId) => {
    if (!templateId) {
      addToast('生成 DOCX 前需要先保存模板。', 'error');
      return null;
    }

    setRunning(true);
    try {
      const result = await api.createRun({
        mode: 'generate',
        template_id: templateId,
      });
      dispatch({ type: 'SET_CURRENT_RUN', payload: result });
      await refreshRuns();
      if (result.status === 'succeeded') {
        addToast('DOCX 已生成。', 'success');
      } else {
        addToast(`生成失败：${result.error_summary || '未知错误'}`, 'error');
      }
      return result;
    } catch (err) {
      addToast(`生成失败：${err.message || '未知错误'}`, 'error');
      return null;
    } finally {
      setRunning(false);
    }
  }, [addToast, dispatch, refreshRuns]);

  return {
    runs: state.runs,
    running,
    refreshRuns,
    executeDraftRun,
    executeGenerateRun,
  };
}

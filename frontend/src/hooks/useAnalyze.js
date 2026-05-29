import { useCallback, useState } from 'react';
import { api } from '../api/client';
import { useWorkbench } from './useWorkbench';

export function useAnalyze() {
  const { dispatch, addToast } = useWorkbench();
  const [analyzing, setAnalyzing] = useState(false);

  const analyze = useCallback(async (input, isFile = false) => {
    setAnalyzing(true);
    try {
      const result = isFile
        ? await api.analyzeUpload(input, { mock_mode: true })
        : await api.analyze(input, { mock_mode: true });
      dispatch({
        type: 'LOAD_TEMPLATE',
        payload: {
          id: null,
          name: '导入模板',
          content: result.template,
          fillings: result.fillings || {},
        },
      });
      addToast('导入并分析完成。', 'success');
      return result;
    } catch (err) {
      addToast(`分析失败：${err.message || '未知错误'}`, 'error');
      return null;
    } finally {
      setAnalyzing(false);
    }
  }, [addToast, dispatch]);

  const analyzeSuggestions = useCallback(async (template, config = {}) => {
    setAnalyzing(true);
    try {
      const result = await api.analyzeSuggestions(template, config);
      dispatch({ type: 'SET_AI_SUGGESTIONS', payload: result.suggestions || [] });
      addToast('已生成 AI 扫描建议。', 'success');
      return result.suggestions || [];
    } catch (err) {
      addToast(`AI 扫描失败：${err.message || '未知错误'}`, 'error');
      return [];
    } finally {
      setAnalyzing(false);
    }
  }, [addToast, dispatch]);

  return { analyze, analyzeSuggestions, analyzing };
}

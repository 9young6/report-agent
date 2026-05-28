import { useCallback, useState } from 'react';
import { api } from '../api/client';
import { useWorkbench } from '../context/WorkbenchContext';

export function useAnalyze() {
  const { dispatch, addToast } = useWorkbench();
  const [analyzing, setAnalyzing] = useState(false);

  const analyze = useCallback(async (input, isFile = false) => {
    setAnalyzing(true);
    try {
      const result = isFile
        ? await api.analyzeUpload(input)
        : await api.analyze(input);
      dispatch({
        type: 'SET_TEMPLATE',
        payload: {
          content: result.template,
          fillings: result.fillings || {},
        },
      });
      addToast('分析完成');
      return result;
    } catch (err) {
      addToast('分析失败: ' + (err.message || '未知错误'), 'error');
      return null;
    } finally {
      setAnalyzing(false);
    }
  }, [dispatch, addToast]);

  return { analyze, analyzing };
}

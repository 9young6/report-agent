import { useCallback, useState, useEffect } from 'react';
import { api } from '../api/client';
import { useWorkbench } from './useWorkbench';

export function useTemplates() {
  const { state, dispatch, addToast } = useWorkbench();
  const [templates, setTemplates] = useState([]);
  const [loading, setLoading] = useState(false);

  const refreshTemplates = useCallback(async () => {
    try {
      const list = await api.listTemplates();
      setTemplates(list);
    } catch (err) {
      console.error('Failed to load templates:', err);
    }
  }, []);

  // eslint-disable-next-line react-hooks/set-state-in-effect
  useEffect(() => { refreshTemplates(); }, [refreshTemplates]);

  const loadTemplate = useCallback(async (id) => {
    setLoading(true);
    try {
      const record = await api.getTemplate(id);
      dispatch({
        type: 'SET_TEMPLATE',
        payload: {
          content: record.markdown_source,
          name: record.name,
          fillings: record.fillings || {},
          id: record.id,
        },
      });
      dispatch({ type: 'SET_TEMPLATE_CLEAN' });
    } catch (err) {
      addToast('加载模板失败: ' + (err.message || '未知错误'), 'error');
    } finally {
      setLoading(false);
    }
  }, [dispatch, addToast]);

  const saveTemplate = useCallback(async () => {
    const { template } = state;
    if (!template.content.trim()) {
      addToast('模板内容不能为空', 'error');
      return;
    }
    setLoading(true);
    try {
      const payload = {
        name: template.name || 'Untitled',
        markdown_source: template.content,
        fillings: template.fillings,
      };
      if (template.id) {
        await api.updateTemplate(template.id, payload);
        addToast('模板已更新');
      } else {
        const created = await api.createTemplate(payload);
        dispatch({ type: 'SET_TEMPLATE', payload: { id: created.id } });
        addToast('模板已保存');
      }
      dispatch({ type: 'SET_TEMPLATE_CLEAN' });
      await refreshTemplates();
    } catch (err) {
      addToast('保存失败: ' + (err.message || '未知错误'), 'error');
    } finally {
      setLoading(false);
    }
  }, [state, dispatch, addToast, refreshTemplates]);

  const deleteTemplate = useCallback(async (id) => {
    try {
      await api.deleteTemplate(id);
      await refreshTemplates();
      addToast('模板已删除');
    } catch {
      addToast('删除失败', 'error');
    }
  }, [refreshTemplates, addToast]);

  const newTemplate = useCallback(() => {
    dispatch({
      type: 'SET_TEMPLATE',
      payload: { content: '', name: 'Untitled', fillings: {}, id: null },
    });
  }, [dispatch]);

  return { templates, loading, loadTemplate, saveTemplate, deleteTemplate, newTemplate, refreshTemplates };
}

import { useCallback, useState } from 'react';
import { api } from '../api/client';
import { useWorkbench } from './useWorkbench';

export function useTemplates() {
  const { state, dispatch, addToast } = useWorkbench();
  const [templates, setTemplates] = useState([]);
  const [loading, setLoading] = useState(false);

  const refreshTemplates = useCallback(async () => {
    try {
      setTemplates(await api.listTemplates());
    } catch (err) {
      console.error('Failed to load templates:', err);
    }
  }, []);

  const loadTemplate = useCallback(async (id) => {
    setLoading(true);
    try {
      const record = await api.getTemplate(id);
      dispatch({
        type: 'LOAD_TEMPLATE',
        payload: {
          id: record.id,
          name: record.name,
          content: record.markdown_source,
          fillings: record.fillings || {},
          lastSavedAt: record.updated_at || record.created_at || null,
        },
      });
    } catch (err) {
      addToast(`加载模板失败：${err.message || '未知错误'}`, 'error');
    } finally {
      setLoading(false);
    }
  }, [addToast, dispatch]);

  const saveTemplate = useCallback(async () => {
    const { template } = state;
    if (!template.content.trim()) {
      addToast('模板内容不能为空。', 'error');
      return null;
    }

    setLoading(true);
    try {
      const payload = {
        name: template.name || '未命名模板',
        markdown_source: template.content,
        fillings: template.fillings || {},
      };
      const record = template.id
        ? await api.updateTemplate(template.id, payload)
        : await api.createTemplate(payload);

      dispatch({
        type: 'LOAD_TEMPLATE',
        payload: {
          id: record.id,
          name: record.name,
          content: record.markdown_source,
          fillings: record.fillings || {},
          lastSavedAt: record.updated_at || record.created_at || null,
        },
      });
      addToast(template.id ? '模板已保存。' : '模板已创建。', 'success');
      await refreshTemplates();
      return record;
    } catch (err) {
      addToast(`保存失败：${err.message || '未知错误'}`, 'error');
      return null;
    } finally {
      setLoading(false);
    }
  }, [addToast, dispatch, refreshTemplates, state]);

  const deleteTemplate = useCallback(async (id) => {
    try {
      await api.deleteTemplate(id);
      await refreshTemplates();
      addToast('模板已删除。', 'success');
    } catch (err) {
      addToast(`删除失败：${err.message || '未知错误'}`, 'error');
    }
  }, [addToast, refreshTemplates]);

  const newTemplate = useCallback(() => {
    dispatch({
      type: 'LOAD_TEMPLATE',
      payload: {
        id: null,
        name: '未命名模板',
        content: '',
        fillings: {},
        lastSavedAt: null,
      },
    });
  }, [dispatch]);

  return {
    templates,
    loading,
    refreshTemplates,
    loadTemplate,
    saveTemplate,
    deleteTemplate,
    newTemplate,
  };
}

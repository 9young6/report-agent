import { useCallback } from 'react';
import { api } from '../api/client';
import { useWorkbench } from './useWorkbench';
import { applySyncedDraft } from '../workbench/workflow';

export function useTemplates(setTemplates = () => {}) {
  const { state, dispatch, addToast } = useWorkbench();

  const refreshTemplates = useCallback(async () => {
    try {
      const list = await api.listTemplates();
      setTemplates(list);
    } catch (err) {
      console.error('Failed to load templates:', err);
    }
  }, [setTemplates]);

  const loadTemplate = useCallback(async (id) => {
    try {
      const record = await api.getTemplate(id);
      dispatch({
        type: 'SET_TEMPLATE',
        payload: applySyncedDraft(state.template, {
          id: record.id,
          name: record.name,
          markdown_source: record.markdown_source,
          fillings: record.fillings || {},
          example_params: record.example_params || {},
          note: record.note,
        }),
      });
      dispatch({ type: 'SET_TEMPLATE_CLEAN' });
    } catch (err) {
      addToast('加载模板失败: ' + (err.message || '未知错误'), 'error');
    }
  }, [dispatch, state.template, addToast]);

  const saveTemplate = useCallback(async () => {
    const { template } = state;
    if (!template.content.trim()) {
      addToast('模板内容不能为空', 'error');
      return null;
    }
    try {
      const payload = {
        name: template.name || 'Untitled',
        markdown_source: template.content,
        fillings: template.fillings,
        example_params: template.exampleParams || {},
        note: template.note || null,
      };
      let saved;
      const templateId = template.templateId ?? template.id ?? null;
      if (templateId) {
        saved = await api.updateTemplate(templateId, payload);
        addToast('模板已更新');
      } else {
        saved = await api.createTemplate(payload);
        dispatch({ type: 'SET_TEMPLATE', payload: { templateId: saved.id, id: saved.id } });
        addToast('模板已保存');
      }
      dispatch({ type: 'SET_TEMPLATE_CLEAN' });
      await refreshTemplates();
      return saved;
    } catch (err) {
      addToast('保存失败: ' + (err.message || '未知错误'), 'error');
      return null;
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
      payload: {
        content: '',
        name: 'Untitled',
        fillings: {},
        exampleParams: {},
        note: '',
        id: null,
        templateId: null,
      },
    });
    dispatch({ type: 'SET_TEMPLATE_CLEAN' });
  }, [dispatch]);

  return { loadTemplate, saveTemplate, deleteTemplate, newTemplate, refreshTemplates };
}

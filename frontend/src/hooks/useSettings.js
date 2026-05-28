import { useCallback, useEffect } from 'react';
import { api } from '../api/client';
import { useWorkbench } from '../context/WorkbenchContext';

export function useSettings() {
  const { state, dispatch, addToast } = useWorkbench();

  useEffect(() => {
    api.getSettings()
      .then(s => dispatch({ type: 'SET_SETTINGS', payload: s }))
      .catch(err => console.error('Failed to load settings:', err));
  }, [dispatch]);

  const updateSettings = useCallback(async (patch) => {
    try {
      const updated = await api.updateSettings(patch);
      dispatch({ type: 'SET_SETTINGS', payload: updated });
    } catch (err) {
      addToast('设置更新失败', 'error');
    }
  }, [dispatch, addToast]);

  return { settings: state.settings, updateSettings };
}

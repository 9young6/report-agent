import { useEffect, useMemo, useCallback, useState } from 'react';
import { useWorkbench } from '../hooks/useWorkbench';
import { useTemplates } from '../hooks/useTemplates';
import { useRuns } from '../hooks/useRuns';
import { useSettings } from '../hooks/useSettings';
import Header from '../components/layout/Header';
import MarkdownEditor from '../components/editor/MarkdownEditor';
import BottomBar from '../components/layout/BottomBar';
import TemplateSidebar from '../components/panels/TemplateSidebar';
import FillingPanel from '../components/panels/FillingPanel';
import SettingsPanel from '../components/panels/SettingsPanel';
import RunHistoryDrawer from '../components/panels/RunHistoryDrawer';
import ImportDialog from '../components/import/ImportDialog';
import ToastContainer from '../components/common/ToastContainer';
import { buildSyncPayload, applySyncedDraft, buildValidationPayload, buildWorkbenchFingerprint, derivePlaceholderItems, derivePreviewSource } from '../workbench/workflow';
import { api } from '../api/client';

export default function EditorPage() {
  const { state, dispatch } = useWorkbench();
  const [templates, setTemplates] = useState([]);
  const [validating, setValidating] = useState(false);
  const { refreshTemplates, saveTemplate, deleteTemplate, newTemplate, loadTemplate } = useTemplates(setTemplates);
  const { refreshRuns } = useRuns();
  useSettings();

  useEffect(() => {
    refreshTemplates();
    refreshRuns();
  }, [refreshTemplates, refreshRuns]);

  const fingerprint = useMemo(() => buildWorkbenchFingerprint(state.template, state.settings), [state.template, state.settings]);

  const validationPayload = useMemo(() => buildValidationPayload({
    mode: 'dry_run',
    draft: state.template,
  }), [state.template]);

  const syncDraft = useCallback(async () => {
    const result = await api.syncWorkbench(buildSyncPayload(state.template, state.settings));
    const syncedDraft = applySyncedDraft(state.template, result.draft);
    dispatch({
      type: 'SET_TEMPLATE',
      payload: syncedDraft,
    });
    dispatch({ type: 'SET_TEMPLATE_CLEAN' });
    dispatch({ type: 'MARK_SYNCED', payload: fingerprint });
    if (result.validation) {
      dispatch({ type: 'SET_VALIDATION_RESULT', payload: result.validation });
    }
    return result;
  }, [dispatch, fingerprint, state.settings, state.template]);

  const validateDraft = useCallback(async () => {
    setValidating(true);
    try {
      const result = await api.validate({
      ...validationPayload,
      template: {
        ...validationPayload.template,
        template_id: state.template.templateId ?? state.template.id ?? null,
      },
      });
      dispatch({ type: 'SET_VALIDATION_RESULT', payload: result });
      return result;
    } finally {
      setValidating(false);
    }
  }, [dispatch, state.template.id, state.template.templateId, validationPayload]);

  useEffect(() => {
    if (!state.ui.syncInitialized) {
      dispatch({ type: 'SET_SYNC_INITIALIZED' });
      return;
    }
    if (state.ui.syncFingerprint === fingerprint) {
      return;
    }
    let cancelled = false;
    void syncDraft().catch((error) => {
      if (!cancelled) {
        console.error('sync failed', error);
      }
    });
    return () => {
      cancelled = true;
    };
  }, [dispatch, fingerprint, state.ui.syncFingerprint, state.ui.syncInitialized, syncDraft]);

  const placeholderItems = useMemo(() => derivePlaceholderItems({
    markdown: state.template.content,
    fillings: state.template.fillings,
    validationResult: state.ui.validationResult,
    compiledBindings: state.ui.validationResult?.bindings || {},
  }), [state.template.content, state.template.fillings, state.ui.validationResult]);

  const preview = derivePreviewSource({
    markdown: state.template.content,
    currentRun: state.runs.current,
    templateId: state.template.templateId ?? state.template.id,
    dirty: state.template.dirty,
  });

  return (
    <div className="h-screen flex flex-col" style={{ background: 'var(--bg)' }}>
      <Header onNewTemplate={newTemplate} onSaveTemplate={saveTemplate} />
      <div className="flex-1 flex overflow-hidden relative">
        {state.ui.sidebar && (
          <TemplateSidebar
            templates={templates}
            onLoadTemplate={loadTemplate}
            onNewTemplate={newTemplate}
            onDeleteTemplate={deleteTemplate}
          />
        )}
        <main className="flex-1 flex flex-col overflow-hidden">
          <div className="flex-1 overflow-auto">
            <MarkdownEditor />
          </div>
          <div className="px-4 pb-2 text-xs" style={{ color: 'var(--text-muted)' }}>
            占位符：{placeholderItems.map((item) => `${item.name}(${item.status})`).join(' · ') || '无'}
          </div>
        </main>
        {state.ui.panel === 'filling' && <FillingPanel />}
        {state.ui.panel === 'settings' && <SettingsPanel />}
        {state.ui.panel === 'runs' && <RunHistoryDrawer />}
      </div>
      <BottomBar previewLabel={preview.label} onValidate={validateDraft} validating={validating} />
      <ToastContainer />
      {state.ui.importDialog && <ImportDialog />}
    </div>
  );
}

const TEMPLATE_TAB = 'template';
const RUN_SETUP_TAB = 'run_setup';
const RUN_HISTORY_TAB = 'run_history';

function normalizeDraftTemplate(draft) {
  return {
    name: draft.name,
    markdown_source: draft.markdownSource,
    fillings: draft.fillings || {},
    example_params: draft.exampleParams || {},
    note: draft.note ?? null,
  };
}

function parseInputParams(inputParamsText) {
  const text = (inputParamsText || '').trim();
  if (!text) {
    return {};
  }

  try {
    const parsed = JSON.parse(text);
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
      throw new Error('input_params must be a JSON object');
    }
    return parsed;
  } catch (error) {
    throw new Error('Input params must be valid JSON.', { cause: error });
  }
}

function validateFillings(fillings) {
  const missing = Object.entries(fillings || {})
    .filter(([, config]) => !config || !config.type)
    .map(([name]) => name);

  if (missing.length > 0) {
    throw new Error(`Configure filler types before running: ${missing.join(', ')}`);
  }
}

function profileIdsFromSelection(selectedProfilesByType) {
  return Object.values(selectedProfilesByType || {}).map((profile) => profile.id);
}

export function buildRunRequest({
  mode,
  draft,
  inputParamsText,
  selectedProfilesByType,
  runConfig,
}) {
  validateFillings(draft.fillings || {});
  const input_params = parseInputParams(inputParamsText);
  const profile_ids = profileIdsFromSelection(selectedProfilesByType);

  if (mode === 'generate') {
    if (!draft.templateId) {
      throw new Error('Please save the template before generate.');
    }

    const payload = {
      mode,
      template_id: draft.templateId,
      profile_ids,
      input_params,
    };
    if (runConfig && Object.keys(runConfig).length > 0) {
      payload.config = runConfig;
    }
    return payload;
  }

  const payload = {
    mode,
    template: normalizeDraftTemplate(draft),
    profile_ids,
    input_params,
  };
  if (runConfig && Object.keys(runConfig).length > 0) {
    payload.config = runConfig;
  }
  return payload;
}

export function selectProfilesByType(selection, profile) {
  return {
    ...(selection || {}),
    [profile.type]: profile,
  };
}

export function createWorkbenchState(overrides = {}) {
  return {
    draft: {
      templateId: null,
      name: 'Untitled',
      note: '',
      markdownSource: '',
      fillings: {},
      exampleParams: {},
      ...(overrides.draft || {}),
    },
    rightPanelTab: overrides.rightPanelTab || TEMPLATE_TAB,
    dock: {
      isOpen: false,
      activeTab: 'preview',
      previewMarkdown: '',
      failureSummary: null,
      stepLogs: [],
      ...((overrides.dock) || {}),
    },
  };
}

export function applyRunSelection(state, run) {
  return {
    ...state,
    rightPanelTab: RUN_HISTORY_TAB,
    dock: {
      ...state.dock,
      previewMarkdown: run.rendered_markdown ?? state.dock.previewMarkdown,
      failureSummary: run.error_summary ?? null,
      stepLogs: run.step_logs || [],
    },
  };
}

export function applyRunCompletion(state, run) {
  const isSuccess = run.status === 'succeeded';
  const previewMarkdown = isSuccess && run.rendered_markdown
    ? run.rendered_markdown
    : state.dock.previewMarkdown;

  return {
    ...state,
    rightPanelTab: RUN_HISTORY_TAB,
    dock: {
      ...state.dock,
      isOpen: isSuccess ? true : state.dock.isOpen,
      previewMarkdown,
      failureSummary: run.error_summary ?? null,
      stepLogs: run.step_logs || [],
    },
  };
}

export {
  TEMPLATE_TAB,
  RUN_SETUP_TAB,
  RUN_HISTORY_TAB,
};

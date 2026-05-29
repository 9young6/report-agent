export const TEMPLATE_TAB = 'template';
export const RUN_SETUP_TAB = 'run_setup';
export const RUN_HISTORY_TAB = 'run_history';

function parseInputParams(text) {
  const raw = (text || '').trim();
  if (!raw) return {};
  try {
    const parsed = JSON.parse(raw);
    if (!parsed || Array.isArray(parsed) || typeof parsed !== 'object') {
      throw new Error('input_params must be a JSON object');
    }
    return parsed;
  } catch (error) {
    throw new Error(`Invalid input_params JSON: ${error.message}`, { cause: error });
  }
}

function ensureConfiguredFillings(fillings = {}) {
  const missing = Object.entries(fillings)
    .filter(([, config]) => !config?.type)
    .map(([name]) => name);
  if (missing.length > 0) {
    throw new Error(`Configure filler types before running: ${missing.join(', ')}`);
  }
}

export function buildRunRequest({
  mode,
  draft,
  inputParamsText,
  selectedProfilesByType = {},
  runConfig,
}) {
  const input_params = parseInputParams(inputParamsText);
  ensureConfiguredFillings(draft?.fillings);

  const profile_ids = Object.values(selectedProfilesByType)
    .map((profile) => profile?.id)
    .filter((id) => id !== undefined && id !== null);

  const payload = {
    mode,
    input_params,
    profile_ids,
  };

  if (mode === 'generate') {
    if (!draft?.templateId) {
      throw new Error('Please save the draft before generating.');
    }
    payload.template_id = draft.templateId;
  } else {
    payload.template = {
      name: draft?.name || 'Untitled',
      markdown_source: draft?.markdownSource || '',
      fillings: draft?.fillings || {},
      example_params: draft?.exampleParams || {},
      note: draft?.note ?? null,
    };
  }

  if (runConfig && Object.keys(runConfig).length > 0) {
    payload.config = { ...runConfig };
  }

  return payload;
}

export function selectProfilesByType(current = {}, profile) {
  if (!profile?.type) return { ...current };
  return {
    ...current,
    [profile.type]: {
      id: profile.id,
      type: profile.type,
    },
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
      ...overrides.draft,
    },
    editor: {
      sourceMode: false,
      ...overrides.editor,
    },
    activePlaceholder: overrides.activePlaceholder ?? null,
    rightPanelTab: overrides.rightPanelTab || TEMPLATE_TAB,
    dock: {
      isOpen: false,
      activeTab: 'preview',
      previewMarkdown: '',
      failureSummary: null,
      stepLogs: [],
      ...overrides.dock,
    },
  };
}

export function setEditorSourceMode(state, sourceMode) {
  return {
    ...state,
    editor: {
      ...state.editor,
      sourceMode: Boolean(sourceMode),
    },
  };
}

export function selectPlaceholderByName(state, name) {
  return {
    ...state,
    activePlaceholder: name,
    rightPanelTab: TEMPLATE_TAB,
  };
}

export function applyRunSelection(state, run) {
  return {
    ...state,
    rightPanelTab: RUN_HISTORY_TAB,
    dock: {
      ...state.dock,
      previewMarkdown: run?.rendered_markdown || state.dock.previewMarkdown,
      failureSummary: run?.error_summary || null,
      stepLogs: run?.step_logs || [],
    },
  };
}

export function applyRunCompletion(state, run) {
  const succeeded = run?.status === 'succeeded' && Boolean(run?.rendered_markdown);
  return {
    ...state,
    rightPanelTab: RUN_HISTORY_TAB,
    dock: {
      ...state.dock,
      isOpen: succeeded ? true : state.dock.isOpen,
      previewMarkdown: succeeded ? run.rendered_markdown : state.dock.previewMarkdown,
      failureSummary: succeeded ? null : (run?.error_summary || state.dock.failureSummary || null),
      stepLogs: run?.step_logs || [],
    },
  };
}

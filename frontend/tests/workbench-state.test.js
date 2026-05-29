import assert from 'node:assert/strict';
import test from 'node:test';

let workbenchStateModule;

try {
  workbenchStateModule = await import('../src/workbench/state.js');
} catch {
  workbenchStateModule = {};
}

const {
  TEMPLATE_TAB,
  RUN_SETUP_TAB,
  RUN_HISTORY_TAB,
  buildRunRequest,
  createWorkbenchState,
  selectProfilesByType,
  applyRunCompletion,
  applyRunSelection,
  setEditorSourceMode,
  selectPlaceholderByName,
} = workbenchStateModule;

function buildDraft(overrides = {}) {
  return {
    templateId: 17,
    name: 'Quarterly Report',
    note: 'note',
    markdownSource: '# {{company}}\n\n{% summary %}',
    fillings: { summary: { type: 'llm', prompt: 'Summarize {{company}}' } },
    exampleParams: { company: 'Acme' },
    ...overrides,
  };
}

function buildRun(overrides = {}) {
  return {
    id: 9,
    mode: 'dry_run',
    status: 'succeeded',
    rendered_markdown: '# Acme',
    error_summary: null,
    step_logs: [{ step: 'completed', message: 'done' }],
    started_at: '2026-05-26T00:00:00Z',
    finished_at: '2026-05-26T00:00:01Z',
    ...overrides,
  };
}

test('buildRunRequest sends inline draft template for dry run', () => {
  assert.equal(typeof buildRunRequest, 'function');

  const payload = buildRunRequest({
    mode: 'dry_run',
    draft: buildDraft({ templateId: null }),
    inputParamsText: '{\n  "company": "Acme"\n}',
    selectedProfilesByType: {
      llm: { id: 4, type: 'llm' },
      output: { id: 8, type: 'output' },
    },
  });

  assert.deepEqual(payload, {
    mode: 'dry_run',
    template: {
      name: 'Quarterly Report',
      markdown_source: '# {{company}}\n\n{% summary %}',
      fillings: { summary: { type: 'llm', prompt: 'Summarize {{company}}' } },
      example_params: { company: 'Acme' },
      note: 'note',
    },
    profile_ids: [4, 8],
    input_params: { company: 'Acme' },
  });
});

test('buildRunRequest sends template_id for generate and blocks unsaved drafts', () => {
  assert.equal(typeof buildRunRequest, 'function');

  assert.throws(
    () =>
      buildRunRequest({
        mode: 'generate',
        draft: buildDraft({ templateId: null }),
        inputParamsText: '{"company":"Acme"}',
        selectedProfilesByType: {},
      }),
    /save/i,
  );

  const payload = buildRunRequest({
    mode: 'generate',
    draft: buildDraft({ templateId: 21 }),
    inputParamsText: '{"company":"Globex"}',
    selectedProfilesByType: { llm: { id: 5, type: 'llm' } },
  });

  assert.deepEqual(payload, {
    mode: 'generate',
    template_id: 21,
    profile_ids: [5],
    input_params: { company: 'Globex' },
  });
});

test('buildRunRequest rejects invalid input_params json', () => {
  assert.equal(typeof buildRunRequest, 'function');

  assert.throws(
    () =>
      buildRunRequest({
        mode: 'dry_run',
        draft: buildDraft(),
        inputParamsText: '{"company": ',
        selectedProfilesByType: {},
      }),
    /json/i,
  );
});

test('buildRunRequest rejects unconfigured placeholders before execution', () => {
  assert.equal(typeof buildRunRequest, 'function');

  assert.throws(
    () =>
      buildRunRequest({
        mode: 'dry_run',
        draft: buildDraft({
          fillings: {
            summary: { type: null },
          },
        }),
        inputParamsText: '{"company":"Acme"}',
        selectedProfilesByType: {},
      }),
    /Configure filler types/i,
  );
});

test('buildRunRequest includes fallback generator config when provided', () => {
  assert.equal(typeof buildRunRequest, 'function');

  const payload = buildRunRequest({
    mode: 'dry_run',
    draft: buildDraft({ templateId: null }),
    inputParamsText: '{"company":"Acme"}',
    selectedProfilesByType: {},
    runConfig: { mock_mode: true, llm_model: 'qwen-72b' },
  });

  assert.deepEqual(payload.config, {
    mock_mode: true,
    llm_model: 'qwen-72b',
  });
});

test('selectProfilesByType keeps one profile per type and derives stable ids', () => {
  assert.equal(typeof selectProfilesByType, 'function');

  const selection = selectProfilesByType({}, { id: 1, type: 'llm' });
  const nextSelection = selectProfilesByType(selection, { id: 2, type: 'llm' });
  const finalSelection = selectProfilesByType(nextSelection, { id: 7, type: 'output' });

  assert.deepEqual(finalSelection, {
    llm: { id: 2, type: 'llm' },
    output: { id: 7, type: 'output' },
  });
});

test('selecting a historical run does not overwrite the current draft', () => {
  assert.equal(typeof createWorkbenchState, 'function');
  assert.equal(typeof applyRunSelection, 'function');

  const state = createWorkbenchState({
    draft: buildDraft({ markdownSource: '# Live Draft' }),
    rightPanelTab: TEMPLATE_TAB,
    dock: { isOpen: false, activeTab: 'preview', previewMarkdown: '# Current Preview', failureSummary: null, stepLogs: [] },
  });

  const next = applyRunSelection(
    state,
    buildRun({
      id: 99,
      rendered_markdown: '# Historical Preview',
      step_logs: [{ step: 'completed', message: 'loaded' }],
    }),
  );

  assert.equal(next.draft.markdownSource, '# Live Draft');
  assert.equal(next.rightPanelTab, RUN_HISTORY_TAB);
  assert.equal(next.dock.previewMarkdown, '# Historical Preview');
});

test('failed runs preserve the last successful preview', () => {
  assert.equal(typeof createWorkbenchState, 'function');
  assert.equal(typeof applyRunCompletion, 'function');

  const state = createWorkbenchState({
    rightPanelTab: RUN_SETUP_TAB,
    dock: {
      isOpen: true,
      activeTab: 'preview',
      previewMarkdown: '# Last Good Preview',
      failureSummary: null,
      stepLogs: [],
    },
  });

  const next = applyRunCompletion(
    state,
    buildRun({
      id: 101,
      status: 'failed',
      rendered_markdown: null,
      error_summary: 'LLM timeout',
      step_logs: [{ step: 'failed', message: 'LLM timeout' }],
    }),
  );

  assert.equal(next.dock.previewMarkdown, '# Last Good Preview');
  assert.equal(next.dock.failureSummary, 'LLM timeout');
  assert.equal(next.rightPanelTab, RUN_HISTORY_TAB);
});

test('successful dry runs auto-open the preview dock', () => {
  assert.equal(typeof createWorkbenchState, 'function');
  assert.equal(typeof applyRunCompletion, 'function');

  const state = createWorkbenchState({
    dock: {
      isOpen: false,
      activeTab: 'preview',
      previewMarkdown: '',
      failureSummary: null,
      stepLogs: [],
    },
  });

  const next = applyRunCompletion(state, buildRun());

  assert.equal(next.dock.isOpen, true);
  assert.equal(next.dock.previewMarkdown, '# Acme');
  assert.equal(next.rightPanelTab, RUN_HISTORY_TAB);
});

test('setEditorSourceMode toggles editor mode without disturbing the draft', () => {
  assert.equal(typeof setEditorSourceMode, 'function');

  const state = createWorkbenchState({
    draft: buildDraft(),
    editor: { sourceMode: false },
  });

  const next = setEditorSourceMode(state, true);

  assert.equal(next.editor.sourceMode, true);
  assert.equal(next.draft.name, 'Quarterly Report');
});

test('selectPlaceholderByName stores the active placeholder for chip selection', () => {
  assert.equal(typeof selectPlaceholderByName, 'function');

  const state = createWorkbenchState({
    activePlaceholder: null,
  });

  const next = selectPlaceholderByName(state, 'summary');

  assert.equal(next.activePlaceholder, 'summary');
  assert.equal(next.rightPanelTab, TEMPLATE_TAB);
});

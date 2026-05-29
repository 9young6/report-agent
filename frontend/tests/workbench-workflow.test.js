import assert from 'node:assert/strict';
import test from 'node:test';

let workflowModule;

try {
  workflowModule = await import('../src/workbench/workflow.js');
} catch {
  workflowModule = {};
}

const {
  buildSyncPayload,
  buildValidationPayload,
  buildWorkbenchFingerprint,
  applySyncedDraft,
  clearValidationState,
  applyValidationResult,
  derivePlaceholderItems,
  derivePreviewSource,
  applySuggestion,
  applyAllSuggestions,
  buildRunRequest,
} = workflowModule;

test('buildSyncPayload sends draft and settings in canonical shape', () => {
  assert.equal(typeof buildSyncPayload, 'function');

  const payload = buildSyncPayload(
    {
      templateId: 9,
      name: 'Draft',
      markdownSource: '# Report\n\n{% summary %}',
      fillings: { summary: { type: 'llm' } },
      exampleParams: { company: 'Acme' },
      note: 'note',
    },
    { mock_mode: true },
  );

  assert.deepEqual(payload, {
    draft: {
      template_id: 9,
      name: 'Draft',
      markdown_source: '# Report\n\n{% summary %}',
      fillings: { summary: { type: 'llm' } },
      example_params: { company: 'Acme' },
      note: 'note',
    },
    settings: { mock_mode: true },
  });
});

test('buildSyncPayload falls back to legacy draft id when templateId is absent', () => {
  const payload = buildSyncPayload(
    {
      id: 77,
      name: 'Legacy Draft',
      markdownSource: '# Legacy',
      fillings: {},
      exampleParams: {},
      note: null,
    },
    {},
  );

  assert.equal(payload.draft.template_id, 77);
});

test('buildValidationPayload normalizes a draft for validation', () => {
  assert.equal(typeof buildValidationPayload, 'function');

  const payload = buildValidationPayload({
    mode: 'generate',
    draft: {
      templateId: 18,
      name: 'Draft',
      markdownSource: '# Draft',
      fillings: { summary: { type: 'llm' } },
      exampleParams: { company: 'Acme' },
      note: 'note',
    },
  });

  assert.deepEqual(payload, {
    mode: 'generate',
    template: {
      name: 'Draft',
      markdown_source: '# Draft',
      fillings: { summary: { type: 'llm' } },
      example_params: { company: 'Acme' },
      note: 'note',
    },
  });
});

test('buildValidationPayload accepts legacy draft id', () => {
  const payload = buildValidationPayload({
    mode: 'dry_run',
    draft: {
      id: 55,
      name: 'Legacy Draft',
      markdownSource: '# Draft',
      fillings: {},
      exampleParams: {},
      note: null,
    },
  });

  assert.equal(payload.template.name, 'Legacy Draft');
});

test('buildWorkbenchFingerprint captures canonical draft and settings state', () => {
  assert.equal(typeof buildWorkbenchFingerprint, 'function');

  const fingerprint = buildWorkbenchFingerprint(
    {
      templateId: 42,
      name: 'Canonical',
      markdownSource: '# Draft',
      fillings: { summary: { type: 'llm' } },
      exampleParams: { company: 'Acme' },
      note: 'synced',
    },
    { mock_mode: true },
  );

  const parsed = JSON.parse(fingerprint);
  assert.equal(parsed.templateId, 42);
  assert.equal(parsed.name, 'Canonical');
  assert.deepEqual(parsed.settings, { mock_mode: true });
});

test('applySyncedDraft clears dirty state and preserves canonical backend ids', () => {
  assert.equal(typeof applySyncedDraft, 'function');

  const next = applySyncedDraft(
    {
      templateId: null,
      name: 'Local',
      markdownSource: '',
      fillings: {},
      exampleParams: {},
      note: '',
      dirty: true,
    },
    {
      id: 42,
      name: 'Canonical',
      markdown_source: '# Report',
      fillings: { summary: { type: 'llm' } },
      example_params: { company: 'Acme' },
      note: 'synced',
    },
  );

  assert.equal(next.templateId, 42);
  assert.equal(next.name, 'Canonical');
  assert.equal(next.markdownSource, '# Report');
  assert.equal(next.dirty, false);
});

test('validation helpers clear and reapply validation state', () => {
  assert.equal(typeof clearValidationState, 'function');
  assert.equal(typeof applyValidationResult, 'function');

  const cleared = clearValidationState({ validationResult: { ok: true }, other: 1 });
  assert.equal(cleared.validationResult, null);

  const applied = applyValidationResult(cleared, { ok: false, checks: [] });
  assert.equal(applied.validationResult.ok, false);
  assert.equal(applied.validationError, null);
});

test('derivePlaceholderItems classifies placeholder states from fillings and validation', () => {
  assert.equal(typeof derivePlaceholderItems, 'function');

  const items = derivePlaceholderItems({
    markdown: '# Report\n\n{% summary %}\n\n{% data %}',
    fillings: {
      summary: { type: 'llm' },
      data: {},
    },
    validationResult: {
      checks: [
        { name: 'data', level: 'error', code: 'missing-filler-type' },
      ],
      bindings: { summary: { placeholder: { line: 3 } }, data: { placeholder: { line: 5 } } },
    },
  });

  assert.deepEqual(items.map((item) => item.name), ['summary', 'data']);
  assert.equal(items[0].status, 'passed');
  assert.equal(items[1].status, 'error');
});

test('preview source prefers latest successful run over draft markdown', () => {
  assert.equal(typeof derivePreviewSource, 'function');

  const preview = derivePreviewSource({
    markdown: '# Draft',
    currentRun: {
      status: 'succeeded',
      rendered_markdown: '# Rendered',
      started_at: '2026-05-29T02:00:00Z',
    },
    templateId: 3,
    dirty: true,
  });

  assert.equal(preview.mode, 'run');
  assert.equal(preview.markdown, '# Rendered');
});

test('applySuggestion and applyAllSuggestions rewrite markdown and fillings', () => {
  assert.equal(typeof applySuggestion, 'function');
  assert.equal(typeof applyAllSuggestions, 'function');

  const one = applySuggestion(
    '# Report\n\nLong paragraph that should be replaced.\n',
    {},
    {
      name: 'summary',
      start: 11,
      end: 49,
      config: { type: 'llm' },
    },
  );

  assert.ok(one.markdown.includes('{% summary %}'));
  assert.equal(one.fillings.summary.type, 'llm');

  const many = applyAllSuggestions({
    markdown: '# Report\n\nLong paragraph one.\n\nLong paragraph two.\n',
    fillings: {},
    suggestions: [
      { id: 'a', name: 'one', start: 11, end: 29, config: { type: 'llm' } },
      { id: 'b', name: 'two', start: 31, end: 49, config: { type: 'llm' } },
    ],
    ignoredIds: new Set(['b']),
  });

  assert.ok(many.markdown.includes('{% one %}'));
  assert.ok(!many.markdown.includes('{% two %}'));
});

test('buildRunRequest blocks unsaved generate and formats dry run payloads', () => {
  assert.equal(typeof buildRunRequest, 'function');

  const payload = buildRunRequest({
    mode: 'dry_run',
    draft: {
      templateId: null,
      name: 'Draft',
      markdownSource: '# Draft',
      fillings: { summary: { type: 'llm' } },
      exampleParams: {},
      note: null,
    },
    inputParamsText: '{"company":"Acme"}',
    selectedProfilesByType: { llm: { id: 2, type: 'llm' } },
  });

  assert.deepEqual(payload.template.name, 'Draft');
  assert.equal(payload.profile_ids[0], 2);

  assert.throws(
    () =>
      buildRunRequest({
        mode: 'generate',
        draft: {
          templateId: null,
          name: 'Draft',
          markdownSource: '# Draft',
          fillings: { summary: { type: 'llm' } },
          exampleParams: {},
          note: null,
        },
        inputParamsText: '{"company":"Acme"}',
        selectedProfilesByType: {},
      }),
    /save/i,
  );
});

test('buildRunRequest accepts a legacy draft id for generate', () => {
  const payload = buildRunRequest({
    mode: 'generate',
    draft: {
      id: 88,
      name: 'Legacy Draft',
      markdownSource: '# Draft',
      fillings: { summary: { type: 'llm' } },
      exampleParams: {},
      note: null,
    },
    inputParamsText: '{}',
    selectedProfilesByType: {},
  });

  assert.equal(payload.template_id, 88);
});

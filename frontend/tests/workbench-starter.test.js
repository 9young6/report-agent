import assert from 'node:assert/strict';
import test from 'node:test';

let starterModule;
let workbenchStateModule;

try {
  starterModule = await import('../src/workbench/starter.js');
} catch {
  starterModule = {};
}

try {
  workbenchStateModule = await import('../src/workbench/state.js');
} catch {
  workbenchStateModule = {};
}

const { createBlankDraft } = starterModule;
const { buildRunRequest } = workbenchStateModule;

test('createBlankDraft seeds runnable starter filler configs', () => {
  assert.equal(typeof createBlankDraft, 'function');
  assert.equal(typeof buildRunRequest, 'function');

  const draft = createBlankDraft();

  assert.deepEqual(Object.keys(draft.fillings || {}).sort(), [
    'conclusion',
    'data_table',
    'summary',
  ]);
  assert.equal(draft.fillings.summary.type, 'llm');
  assert.equal(draft.fillings.data_table.type, 'llm');
  assert.equal(draft.fillings.conclusion.type, 'llm');

  const payload = buildRunRequest({
    mode: 'dry_run',
    draft,
    inputParamsText: JSON.stringify(draft.exampleParams),
    selectedProfilesByType: {},
  });

  assert.equal(payload.mode, 'dry_run');
  assert.equal(payload.template.fillings.summary.type, 'llm');
  assert.equal(payload.template.fillings.data_table.type, 'llm');
  assert.equal(payload.template.fillings.conclusion.type, 'llm');
});

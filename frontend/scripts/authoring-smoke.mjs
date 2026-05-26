import assert from 'node:assert/strict';

import {
  getAuthoringBindings,
  hasAuthoringBinding,
  upsertAuthoringBlock,
} from '../src/utils/authoring.js';

const source = '{% summary %}';
const updated = upsertAuthoringBlock(source, 'summary', {
  type: 'llm',
  prompt: 'Write summary',
});

assert.equal(hasAuthoringBinding(source, 'summary'), false);
assert.ok(updated.startsWith('{% summary %}\n\n```report-agent\n'));
assert.ok(updated.includes('type: "llm"'));
assert.ok(updated.includes('prompt: "Write summary"'));
assert.ok(updated.includes('max_prompt_length: 10000'));

const bindings = getAuthoringBindings(updated);
assert.equal(bindings.length, 1);
assert.equal(bindings[0].name, 'summary');
assert.equal(bindings[0].config.type, 'llm');
assert.equal(bindings[0].config.prompt, 'Write summary');

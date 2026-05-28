import assert from 'node:assert/strict';
import test from 'node:test';

let placeholdersModule;

try {
  placeholdersModule = await import('../src/hooks/usePlaceholders.js');
} catch {
  placeholdersModule = {};
}

const { buildPlaceholderFillings } = placeholdersModule;

test('buildPlaceholderFillings preserves existing configs when analysis omits them', () => {
  assert.equal(typeof buildPlaceholderFillings, 'function');

  const result = buildPlaceholderFillings(
    '# Report\n\n{% summary %}',
    {},
    {
      summary: { type: 'llm', prompt: 'Keep this prompt.' },
      stale: { type: 'table', source: 'old.csv' },
    },
  );

  assert.deepEqual(result, {
    summary: { type: 'llm', prompt: 'Keep this prompt.' },
  });
});

test('buildPlaceholderFillings prefers freshly analyzed configs over fallback values', () => {
  assert.equal(typeof buildPlaceholderFillings, 'function');

  const result = buildPlaceholderFillings(
    '# Report\n\n{% summary %}',
    {
      summary: { type: 'llm', prompt: 'New prompt.' },
    },
    {
      summary: { type: 'llm', prompt: 'Old prompt.' },
    },
  );

  assert.deepEqual(result, {
    summary: { type: 'llm', prompt: 'New prompt.' },
  });
});

import assert from 'node:assert/strict';
import test from 'node:test';

let surfaceModule;

try {
  surfaceModule = await import('../src/utils/editorSurface.js');
} catch {
  surfaceModule = {};
}

const {
  collectPlaceholderMatches,
  findPlaceholderAtOffset,
  buildPlaceholderSurfaceMatches,
  getQuickPlaceholderField,
} = surfaceModule;

test('collectPlaceholderMatches returns every placeholder occurrence', () => {
  assert.equal(typeof collectPlaceholderMatches, 'function');

  const matches = collectPlaceholderMatches('A {% summary %} B {% summary %} C {% data_table %}');

  assert.deepEqual(
    matches.map((item) => [item.name, item.start, item.end]),
    [
      ['summary', 2, 15],
      ['summary', 18, 31],
      ['data_table', 34, 50],
    ],
  );
});

test('findPlaceholderAtOffset returns the matching placeholder range', () => {
  assert.equal(typeof findPlaceholderAtOffset, 'function');

  const text = 'A {% summary %} B';
  const hit = findPlaceholderAtOffset(text, text.indexOf('summary'));
  const miss = findPlaceholderAtOffset(text, 0);

  assert.equal(hit?.name, 'summary');
  assert.equal(hit?.start, 2);
  assert.equal(hit?.end, 15);
  assert.equal(miss, null);
});

test('buildPlaceholderSurfaceMatches hides chips in source mode', () => {
  assert.equal(typeof buildPlaceholderSurfaceMatches, 'function');

  const chips = buildPlaceholderSurfaceMatches({
    markdown: 'A {% summary %} B',
    placeholderMetaByName: {
      summary: {
        status: 'error',
        config: { type: 'llm' },
      },
    },
    selectedPlaceholder: 'summary',
    sourceMode: false,
  });

  assert.equal(chips.length, 1);
  assert.equal(chips[0].status, 'error');
  assert.equal(chips[0].selected, true);
  assert.match(chips[0].className, /placeholder-chip-error/);

  const sourceModeChips = buildPlaceholderSurfaceMatches({
    markdown: 'A {% summary %} B',
    placeholderMetaByName: {
      summary: {
        status: 'passed',
        config: { type: 'llm' },
      },
    },
    sourceMode: true,
  });

  assert.deepEqual(sourceModeChips, []);
});

test('getQuickPlaceholderField maps high-frequency fields by filler type', () => {
  assert.equal(typeof getQuickPlaceholderField, 'function');

  assert.deepEqual(getQuickPlaceholderField('llm'), {
    name: 'prompt',
    label: 'Prompt',
    inputType: 'textarea',
    rows: 4,
    placeholder: 'Describe the output you want',
  });

  assert.deepEqual(getQuickPlaceholderField('rag'), {
    name: 'query',
    label: 'Query',
    inputType: 'textarea',
    rows: 3,
    placeholder: 'Enter the search query',
  });
});

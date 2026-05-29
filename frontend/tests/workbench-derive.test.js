import test from 'node:test';
import assert from 'node:assert/strict';

import {
  derivePlaceholderItems,
  derivePreviewSource,
  applySuggestion,
  applyAllSuggestions,
} from '../src/utils/workbenchDerived.js';

test('derivePlaceholderItems returns unconfigured, pending, error, passed states', () => {
  const items = derivePlaceholderItems({
    markdown: '# Report\n\n{% a %}\n{% b %}\n{% c %}\n{% d %}',
    fillings: {
      a: {},
      b: { type: 'llm', prompt: 'B' },
      c: { type: 'llm', prompt: 'C' },
      d: { type: 'llm', prompt: 'D' },
    },
    validationResult: {
      ok: false,
      checks: [
        { code: 'placeholder-error', name: 'c', message: 'broken', level: 'error' },
      ],
      validated_at: '2026-05-28T10:00:00Z',
    },
    compiledBindings: {
      a: { placeholder: { line: 2, column: 1 } },
      b: { placeholder: { line: 3, column: 1 } },
      c: { placeholder: { line: 4, column: 1 } },
      d: { placeholder: { line: 5, column: 1 } },
    },
  });

  assert.deepEqual(
    items.map((item) => [item.name, item.status]),
    [
      ['a', 'unconfigured'],
      ['b', 'passed'],
      ['c', 'error'],
      ['d', 'passed'],
    ],
  );
});

test('derivePreviewSource prefers matching dry run render over draft markdown', () => {
  const draftPreview = derivePreviewSource({
    markdown: '# Draft',
    currentRun: null,
    templateId: 7,
    dirty: true,
  });
  assert.equal(draftPreview.mode, 'draft');
  assert.equal(draftPreview.label, '草稿预览（未验证）');
  assert.equal(draftPreview.markdown, '# Draft');

  const runPreview = derivePreviewSource({
    markdown: '# Draft',
    currentRun: {
      mode: 'dry_run',
      status: 'succeeded',
      template_id: 7,
      rendered_markdown: '# Rendered',
    },
    templateId: 7,
    dirty: false,
  });
  assert.equal(runPreview.mode, 'run');
  assert.equal(runPreview.label, '基于最新试运行');
  assert.equal(runPreview.markdown, '# Rendered');
});

test('applySuggestion replaces excerpt with placeholder and merges config', () => {
  const markdown = '开头文本\n需要替换的一段话\n结尾文本';
  const suggestion = {
    name: 'summary',
    type: 'llm',
    start: markdown.indexOf('需要替换'),
    end: markdown.indexOf('结尾') - 1,
    config: { prompt: '总结这段内容' },
  };

  const result = applySuggestion(markdown, {}, suggestion);
  assert.match(result.markdown, /\{% summary %\}/);
  assert.deepEqual(result.fillings.summary, { type: 'llm', prompt: '总结这段内容' });
});

test('applyAllSuggestions skips ignored ids and applies remaining suggestions in order', () => {
  const markdown = '第一段需要替换。\n第二段也需要替换。';
  const firstStart = markdown.indexOf('第一段');
  const secondStart = markdown.indexOf('第二段');

  const result = applyAllSuggestions({
    markdown,
    fillings: {},
    suggestions: [
      { id: 's1', name: 'first', type: 'llm', start: firstStart, end: firstStart + 8, config: {} },
      { id: 's2', name: 'second', type: 'llm', start: secondStart, end: secondStart + 8, config: {} },
    ],
    ignoredIds: new Set(['s1']),
  });

  assert.equal(result.markdown.includes('{% first %}'), false);
  assert.equal(result.markdown.includes('{% second %}'), true);
  assert.deepEqual(Object.keys(result.fillings), ['second']);
});

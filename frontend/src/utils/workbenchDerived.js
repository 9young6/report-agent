import { extractPlaceholderNames } from './parser.js';

export function derivePlaceholderItems({
  markdown,
  fillings = {},
  validationResult = null,
  compiledBindings = {},
}) {
  const names = extractPlaceholderNames(markdown || '');
  const checksByName = new Map();
  for (const check of validationResult?.checks || []) {
    if (!check.name) continue;
    const list = checksByName.get(check.name) || [];
    list.push(check);
    checksByName.set(check.name, list);
  }

  return names.map((name) => {
    const config = fillings[name] || {};
    const checks = checksByName.get(name) || [];
    let status = 'pending';
    if (!config.type) {
      status = 'unconfigured';
    } else if (checks.some((item) => item.level === 'error')) {
      status = 'error';
    } else if (validationResult) {
      status = 'passed';
    }

    return {
      name,
      config,
      checks,
      status,
      location: compiledBindings[name]?.placeholder || null,
    };
  });
}

export function derivePreviewSource({
  markdown,
  currentRun,
  templateId,
  dirty,
}) {
  const matchesRun =
    currentRun &&
    currentRun.mode === 'dry_run' &&
    currentRun.status === 'succeeded' &&
    currentRun.rendered_markdown &&
    currentRun.template_id === templateId;

  if (matchesRun) {
    return {
      mode: 'run',
      label: '基于最新试运行',
      markdown: currentRun.rendered_markdown,
    };
  }

  return {
    mode: 'draft',
    label: dirty ? '草稿预览（未验证）' : '草稿预览',
    markdown,
  };
}

export function applySuggestion(markdown, fillings, suggestion) {
  const before = markdown.slice(0, suggestion.start);
  const after = markdown.slice(suggestion.end);
  return {
    markdown: `${before}{% ${suggestion.name} %}${after}`,
    fillings: {
      ...fillings,
      [suggestion.name]: {
        type: suggestion.type,
        ...(suggestion.config || {}),
      },
    },
  };
}

export function applyAllSuggestions({
  markdown,
  fillings,
  suggestions,
  ignoredIds = new Set(),
}) {
  let nextMarkdown = markdown;
  let nextFillings = { ...fillings };
  let offset = 0;

  for (const suggestion of suggestions) {
    if (ignoredIds.has(suggestion.id)) continue;
    const shifted = {
      ...suggestion,
      start: suggestion.start + offset,
      end: suggestion.end + offset,
    };
    const updated = applySuggestion(nextMarkdown, nextFillings, shifted);
    const previousLength = shifted.end - shifted.start;
    const replacementLength = `{% ${suggestion.name} %}`.length;
    offset += replacementLength - previousLength;
    nextMarkdown = updated.markdown;
    nextFillings = updated.fillings;
  }

  return { markdown: nextMarkdown, fillings: nextFillings };
}

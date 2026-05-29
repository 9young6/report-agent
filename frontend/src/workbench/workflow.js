import { extractPlaceholderNames } from '../utils/parser.js';

function canonicalize(value) {
  if (Array.isArray(value)) {
    return value.map((item) => canonicalize(item));
  }
  if (value && typeof value === 'object' && value.constructor === Object) {
    return Object.fromEntries(
      Object.keys(value)
        .sort()
        .map((key) => [key, canonicalize(value[key])]),
    );
  }
  return value;
}

export function normalizeDraftTemplate(draft) {
  return {
    name: draft.name,
    markdown_source: draft.markdownSource,
    fillings: draft.fillings || {},
    example_params: draft.exampleParams || {},
    note: draft.note ?? null,
  };
}

export function buildValidationPayload({
  mode,
  draft,
}) {
  return {
    mode,
    template: normalizeDraftTemplate(draft),
  };
}

export function buildSyncPayload(draft, settings = {}) {
  return {
    draft: {
      template_id: draft.templateId ?? draft.id ?? null,
      name: draft.name,
      markdown_source: draft.markdownSource,
      fillings: draft.fillings || {},
      example_params: draft.exampleParams || {},
      note: draft.note ?? null,
    },
    settings,
  };
}

export function buildWorkbenchFingerprint(draft, settings = {}) {
  return JSON.stringify(canonicalize({
    templateId: draft.templateId ?? draft.id ?? null,
    name: draft.name,
    markdownSource: draft.markdownSource,
    fillings: draft.fillings || {},
    exampleParams: draft.exampleParams || {},
    note: draft.note ?? null,
    settings,
  }));
}

export function applySyncedDraft(draft, responseDraft = {}) {
  return {
    ...draft,
    templateId: responseDraft.template_id ?? responseDraft.id ?? draft.templateId ?? null,
    id: responseDraft.id ?? draft.id ?? responseDraft.template_id ?? draft.templateId ?? null,
    name: responseDraft.name ?? draft.name,
    markdownSource: responseDraft.markdown_source ?? draft.markdownSource,
    fillings: responseDraft.fillings ?? draft.fillings,
    exampleParams: responseDraft.example_params ?? draft.exampleParams,
    note: responseDraft.note ?? draft.note,
    dirty: false,
  };
}

export function clearValidationState(ui) {
  return {
    ...ui,
    validationResult: null,
  };
}

export function applyValidationResult(ui, validationResult) {
  return {
    ...ui,
    validationResult,
    validationError: null,
  };
}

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
    const hasType = Boolean(config.type);
    let status = 'pending';
    if (!hasType) {
      status = 'unconfigured';
    }
    if (checks.some((check) => check.level === 'error')) {
      status = 'error';
    } else if (validationResult) {
      status = hasType ? 'passed' : status;
    }

    return {
      name,
      status,
      config,
      checks,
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
  if (currentRun?.status === 'succeeded' && currentRun?.rendered_markdown) {
    return {
      mode: 'run',
      label: `最近一次成功试运行 · ${currentRun.started_at?.slice(0, 19).replace('T', ' ') || '未知时间'}`,
      markdown: currentRun.rendered_markdown,
    };
  }
  if (templateId && !dirty) {
    return {
      mode: 'saved-template',
      label: '已保存模板预览',
      markdown,
    };
  }
  return {
    mode: 'draft',
    label: '草稿预览',
    markdown,
  };
}

export function applySuggestion(markdown, fillings, suggestion) {
  const nextMarkdown = `${markdown.slice(0, suggestion.start)}{% ${suggestion.name} %}${markdown.slice(suggestion.end)}`;
  return {
    markdown: nextMarkdown,
    fillings: {
      ...fillings,
      [suggestion.name]: suggestion.config || {},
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
  const ordered = [...suggestions]
    .filter((item) => !ignoredIds.has(item.id))
    .sort((a, b) => a.start - b.start);

  let offset = 0;
  for (const suggestion of ordered) {
    const start = suggestion.start + offset;
    const end = suggestion.end + offset;
    nextMarkdown = `${nextMarkdown.slice(0, start)}{% ${suggestion.name} %}${nextMarkdown.slice(end)}`;
    offset += `{% ${suggestion.name} %}`.length - (end - start);
    nextFillings = {
      ...nextFillings,
      [suggestion.name]: suggestion.config || {},
    };
  }

  return {
    markdown: nextMarkdown,
    fillings: nextFillings,
  };
}

export function buildRunRequest({
  mode,
  draft,
  inputParamsText,
  selectedProfilesByType,
  runConfig,
}) {
  const missing = Object.entries(draft.fillings || {})
    .filter(([, config]) => !config || !config.type)
    .map(([name]) => name);
  if (missing.length > 0) {
    throw new Error(`Configure filler types before running: ${missing.join(', ')}`);
  }

  const text = (inputParamsText || '').trim();
  const input_params = text ? JSON.parse(text) : {};
  if (!input_params || typeof input_params !== 'object' || Array.isArray(input_params)) {
    throw new Error('Input params must be valid JSON.');
  }
  const profile_ids = Object.values(selectedProfilesByType || {}).map((profile) => profile.id);

  if (mode === 'generate') {
    const templateId = draft.templateId ?? draft.id ?? null;
    if (!templateId) {
      throw new Error('Please save the template before generate.');
    }
    const payload = {
      mode,
      template_id: templateId,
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

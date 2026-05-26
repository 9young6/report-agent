const PLACEHOLDER_RE = /\{%\s*([^%]+?)\s*%\}/g;
const PARAM_RE = /(\w+)=(["'])(.*?)\2/g;
const BLOCK_RE = /```report-agent\s*\n([\s\S]*?)\n```\s*/g;

const AUTHOR_DEFAULTS = {
  llm: { type: 'llm', prompt: '', system_prompt: '', max_prompt_length: 10000 },
  rag: { type: 'rag', query: '', dataset_id: '', top_k: 5, post_process: {} },
};

function parseParams(inner) {
  const params = {};
  for (const match of inner.matchAll(PARAM_RE)) {
    params[match[1]] = match[3];
  }
  return params;
}

function parsePlaceholder(inner, match) {
  const params = parseParams(inner);
  const nodeSpec = inner.replace(PARAM_RE, '').trim();
  const [name] = nodeSpec.split(/\s+/);
  if (!name) return null;
  return {
    name,
    params,
    start: match.index,
    end: match.index + match[0].length,
  };
}

function getPlaceholders(text) {
  const placeholders = [];
  for (const match of text.matchAll(PLACEHOLDER_RE)) {
    const placeholder = parsePlaceholder(match[1], match);
    if (placeholder) placeholders.push(placeholder);
  }
  return placeholders;
}

function parseYamlValue(raw) {
  const value = raw.trim();
  if (!value) return '';
  if ((value.startsWith('"') && value.endsWith('"')) || (value.startsWith("'") && value.endsWith("'"))) {
    return value.slice(1, -1);
  }
  if (/^-?\d+$/.test(value)) {
    return parseInt(value, 10);
  }
  return value;
}

function parseBlockConfig(body) {
  const lines = body.split('\n');
  const config = {};
  let currentObject = null;

  for (const line of lines) {
    if (!line.trim()) continue;
    const nested = line.match(/^\s+(\w+):\s*(.*)$/);
    if (nested && currentObject) {
      config[currentObject][nested[1]] = parseYamlValue(nested[2]);
      continue;
    }

    const topLevel = line.match(/^(\w+):\s*(.*)$/);
    if (!topLevel) continue;

    const [, key, rawValue] = topLevel;
    if (rawValue.trim() === '') {
      config[key] = {};
      currentObject = key;
    } else {
      config[key] = parseYamlValue(rawValue);
      currentObject = null;
    }
  }

  return config;
}

function serializeYamlValue(value) {
  if (typeof value === 'number') return String(value);
  const text = String(value ?? '');
  return JSON.stringify(text);
}

function serializeAuthorConfig(config) {
  const lines = [];
  for (const [key, value] of Object.entries(config)) {
    if (value === undefined || value === null) continue;
    if (typeof value === 'object' && !Array.isArray(value)) {
      const nestedEntries = Object.entries(value).filter(([, nestedValue]) => nestedValue !== undefined && nestedValue !== null && nestedValue !== '');
      if (nestedEntries.length === 0) continue;
      lines.push(`${key}:`);
      nestedEntries.forEach(([nestedKey, nestedValue]) => {
        lines.push(`  ${nestedKey}: ${serializeYamlValue(nestedValue)}`);
      });
      continue;
    }
    if (value === '') continue;
    lines.push(`${key}: ${serializeYamlValue(value)}`);
  }
  return lines.join('\n');
}

function getBlocks(text) {
  return Array.from(text.matchAll(BLOCK_RE)).map((match) => ({
    start: match.index,
    end: match.index + match[0].length,
    body: match[1],
  }));
}

export function getAuthoringBindings(text) {
  const placeholders = getPlaceholders(text);

  const blocks = getBlocks(text);
  const consumed = new Set();
  const bindings = [];

  placeholders.forEach((placeholder) => {
    let block = null;
    for (const candidate of blocks) {
      if (consumed.has(candidate.start) || candidate.start < placeholder.end) continue;
      const between = text.slice(placeholder.end, candidate.start);
      if (between.trim()) break;
      block = candidate;
      consumed.add(candidate.start);
      break;
    }

    const hasInlineType = Boolean(placeholder.params.type);
    if (!hasInlineType && !block) return;

    const blockConfig = block ? parseBlockConfig(block.body) : {};
    const type = blockConfig.type || placeholder.params.type;
    const defaults = AUTHOR_DEFAULTS[type] || {};
    const config = {
      ...defaults,
      ...placeholder.params,
      ...blockConfig,
    };
    if (type) {
      config.type = type;
    }

    bindings.push({
      name: placeholder.name,
      config,
      placeholder,
      block,
    });
  });

  return bindings;
}

export function getAuthoringConfigMap(text) {
  return Object.fromEntries(
    getAuthoringBindings(text)
      .filter((binding) => binding.config.type)
      .map((binding) => [binding.name, binding.config]),
  );
}

export function hasAuthoringBinding(text, name) {
  return getAuthoringBindings(text).some((binding) => binding.name === name);
}

export function upsertAuthoringBlock(text, name, nextConfig) {
  const bindings = getAuthoringBindings(text);
  const binding = bindings.find((item) => item.name === name);
  const placeholder = binding?.placeholder || getPlaceholders(text).find((item) => item.name === name);
  if (!placeholder) return text;

  const type = nextConfig.type || binding?.config.type || 'llm';
  const config = {
    ...(AUTHOR_DEFAULTS[type] || { type }),
    ...(binding?.config || {}),
    ...nextConfig,
    type,
  };
  const blockText = `\n\n\`\`\`report-agent\n${serializeAuthorConfig(config)}\n\`\`\``;

  if (binding?.block) {
    return `${text.slice(0, binding.block.start)}${blockText}${text.slice(binding.block.end)}`;
  }

  return `${text.slice(0, placeholder.end)}${blockText}${text.slice(placeholder.end)}`;
}

export function removeAuthoringBlock(text, name) {
  const bindings = getAuthoringBindings(text);
  const binding = bindings.find((item) => item.name === name);
  if (!binding?.block) return text;
  return `${text.slice(0, binding.block.start)}${text.slice(binding.block.end)}`;
}

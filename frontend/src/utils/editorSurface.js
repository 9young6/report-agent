const PLACEHOLDER_RE = /\{%\s*(\w+)(?:\s+[^}]*)?\s*%\}/g;

const QUICK_FIELDS = {
  llm: {
    name: 'prompt',
    label: 'Prompt',
    inputType: 'textarea',
    rows: 4,
    placeholder: 'Describe the output you want',
  },
  rag: {
    name: 'query',
    label: 'Query',
    inputType: 'textarea',
    rows: 3,
    placeholder: 'Enter the search query',
  },
  table: {
    name: 'source',
    label: 'Source',
    inputType: 'text',
    placeholder: 'CSV, Excel, or upstream placeholder',
  },
  calc: {
    name: 'expression',
    label: 'Expression',
    inputType: 'text',
    placeholder: "df['amount'].sum()",
  },
  db: {
    name: 'query',
    label: 'SQL',
    inputType: 'textarea',
    rows: 3,
    placeholder: 'SELECT * FROM table LIMIT 10',
  },
  image: {
    name: 'source',
    label: 'Source',
    inputType: 'text',
    placeholder: 'CSV, Excel, or upstream placeholder',
  },
};

export function collectPlaceholderMatches(text) {
  const matches = [];
  for (const match of (text || '').matchAll(PLACEHOLDER_RE)) {
    matches.push({
      name: match[1],
      start: match.index,
      end: match.index + match[0].length,
      raw: match[0],
    });
  }
  return matches;
}

export function findPlaceholderAtOffset(text, offset) {
  const matches = collectPlaceholderMatches(text);
  return matches.find((item) => offset >= item.start && offset <= item.end) || null;
}

export function getQuickPlaceholderField(type) {
  return QUICK_FIELDS[type] || null;
}

export function buildPlaceholderSurfaceMatches({
  markdown,
  placeholderMetaByName = {},
  selectedPlaceholder = null,
  selectedPlaceholderRange = null,
  sourceMode = false,
}) {
  if (sourceMode) return [];

  return collectPlaceholderMatches(markdown || '').map((match) => {
    const meta = placeholderMetaByName[match.name] || {};
    const status = meta.status || (meta.config?.type ? 'pending' : 'unconfigured');
    const selectedByRange =
      selectedPlaceholderRange
      && match.start === selectedPlaceholderRange.start
      && match.end === selectedPlaceholderRange.end;
    return {
      ...match,
      status,
      selected: selectedByRange || selectedPlaceholder === match.name,
      config: meta.config || {},
      className: [
        'placeholder-chip',
        `placeholder-chip-${status}`,
        (selectedByRange || selectedPlaceholder === match.name) ? 'placeholder-chip-selected' : '',
      ]
        .filter(Boolean)
        .join(' '),
    };
  });
}

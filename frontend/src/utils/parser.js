/** Extract {% name %} placeholders from markdown text */
export function extractPlaceholders(text) {
  const matches = text.matchAll(/\{%\s*(\w+)(?:[\s\S]*?)%\}/g);
  const names = new Set();
  const placeholders = [];
  for (const match of matches) {
    const name = match[1];
    if (!names.has(name)) {
      names.add(name);
      placeholders.push({
        name,
        start: match.index,
        end: match.index + match[0].length,
      });
    }
  }
  return placeholders;
}

/** Extract all placeholder names as a unique array */
export function extractPlaceholderNames(text) {
  const matches = text.matchAll(/\{%\s*(\w+)(?:[\s\S]*?)%\}/g);
  const names = new Set();
  for (const match of matches) {
    names.add(match[1]);
  }
  return Array.from(names);
}

/** Extract document outline (headings) from markdown */
export function extractOutline(text) {
  const lines = text.split('\n');
  const headings = [];
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const match = line.match(/^(#{1,6})\s+(.+)$/);
    if (match) {
      headings.push({
        level: match[1].length,
        text: match[2].trim(),
        line: i,
      });
    }
  }
  return headings;
}

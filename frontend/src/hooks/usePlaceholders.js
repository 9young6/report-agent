import { extractPlaceholderNames } from '../utils/parser.js';

export function buildPlaceholderFillings(markdown, currentFillings = {}, analyzedFillings = {}) {
  const names = new Set(extractPlaceholderNames(markdown || ''));
  const next = {};

  for (const name of names) {
    next[name] = currentFillings[name] || analyzedFillings[name] || {};
  }

  return next;
}

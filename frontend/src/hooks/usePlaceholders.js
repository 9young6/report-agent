import { extractPlaceholderNames } from '../utils/parser.js';

export function buildPlaceholderFillings(markdownSource, analyzedFillings = {}, existingFillings = {}) {
  const names = extractPlaceholderNames(markdownSource || '');
  const nextFillings = {};

  for (const name of names) {
    if (Object.prototype.hasOwnProperty.call(analyzedFillings, name)) {
      nextFillings[name] = analyzedFillings[name];
      continue;
    }
    if (Object.prototype.hasOwnProperty.call(existingFillings, name)) {
      nextFillings[name] = existingFillings[name];
    }
  }

  return nextFillings;
}

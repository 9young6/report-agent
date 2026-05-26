import { useState, useCallback } from 'react';
import { extractPlaceholderNames } from '../utils/parser';
import { getAuthoringConfigMap } from '../utils/authoring';
import { FILLER_TYPES } from '../utils/placeholderRegistry';

export function usePlaceholders() {
  const [fillings, setFillings] = useState({});
  const [activePlaceholder, setActivePlaceholder] = useState(null);

  const syncPlaceholders = useCallback((template) => {
    const names = extractPlaceholderNames(template);
    const authoringConfigs = getAuthoringConfigMap(template);
    setFillings((prev) => {
      const next = {};
      for (const name of names) {
        if (authoringConfigs[name]) {
          next[name] = authoringConfigs[name];
        } else if (prev[name]) {
          next[name] = prev[name];
        } else {
          next[name] = { type: null };
        }
      }
      return next;
    });
  }, []);

  const updateFilling = useCallback((name, config) => {
    setFillings((prev) => ({
      ...prev,
      [name]: { ...prev[name], ...config },
    }));
  }, []);

  const setFillingType = useCallback((name, type) => {
    setFillings((prev) => ({
      ...prev,
      [name]: { ...FILLER_TYPES[type]?.defaultConfig, name },
    }));
  }, []);

  const getPlaceholderList = useCallback((template) => {
    const names = extractPlaceholderNames(template);
    return names.map((name) => ({
      name,
      config: fillings[name] || { type: null },
    }));
  }, [fillings]);

  return {
    fillings,
    activePlaceholder,
    setActivePlaceholder,
    syncPlaceholders,
    updateFilling,
    setFillingType,
    getPlaceholderList,
  };
}

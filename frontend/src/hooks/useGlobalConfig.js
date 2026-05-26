import { useState, useCallback } from 'react';

const STORAGE_KEY = 'report-agent-config';

const DEFAULT_CONFIG = {
  services: {
    ragflow_endpoint: '',
    ragflow_api_key: '',
    llm_endpoint: '',
    llm_api_key: '',
    llm_model: 'qwen-72b',
    image_endpoint: '',
  },
  mode: {
    mock_mode: true,
  },
  output: {
    default_output_dir: '.',
    font_name: 'SimSun',
  },
};

function loadConfig() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      // Merge with defaults to handle new fields
      return {
        services: { ...DEFAULT_CONFIG.services, ...parsed.services },
        mode: { ...DEFAULT_CONFIG.mode, ...parsed.mode },
        output: { ...DEFAULT_CONFIG.output, ...parsed.output },
      };
    }
  } catch {
    // ignore parse errors
  }
  return { ...DEFAULT_CONFIG };
}

function saveConfig(config) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(config));
}

export function useGlobalConfig() {
  const [config, setConfig] = useState(loadConfig);

  const updateServices = useCallback((updates) => {
    setConfig((prev) => {
      const next = { ...prev, services: { ...prev.services, ...updates } };
      saveConfig(next);
      return next;
    });
  }, []);

  const updateMode = useCallback((updates) => {
    setConfig((prev) => {
      const next = { ...prev, mode: { ...prev.mode, ...updates } };
      saveConfig(next);
      return next;
    });
  }, []);

  const updateOutput = useCallback((updates) => {
    setConfig((prev) => {
      const next = { ...prev, output: { ...prev.output, ...updates } };
      saveConfig(next);
      return next;
    });
  }, []);

  const resetConfig = useCallback(() => {
    setConfig({ ...DEFAULT_CONFIG });
    saveConfig({ ...DEFAULT_CONFIG });
  }, []);

  return {
    config,
    updateServices,
    updateMode,
    updateOutput,
    resetConfig,
  };
}

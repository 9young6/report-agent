import { useState, useCallback } from 'react';
import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
  timeout: 120000,
});

export function useReportAgent(globalConfig) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const buildConfig = useCallback(() => {
    if (!globalConfig) return {};
    const cfg = {};
    if (globalConfig.mode?.mock_mode !== undefined) {
      cfg.mock_mode = globalConfig.mode.mock_mode;
    }
    if (globalConfig.services?.ragflow_endpoint) {
      cfg.ragflow_endpoint = globalConfig.services.ragflow_endpoint;
    }
    if (globalConfig.services?.ragflow_api_key) {
      cfg.ragflow_api_key = globalConfig.services.ragflow_api_key;
    }
    if (globalConfig.services?.llm_endpoint) {
      cfg.llm_endpoint = globalConfig.services.llm_endpoint;
    }
    if (globalConfig.services?.llm_api_key) {
      cfg.llm_api_key = globalConfig.services.llm_api_key;
    }
    if (globalConfig.services?.llm_model) {
      cfg.llm_model = globalConfig.services.llm_model;
    }
    if (globalConfig.services?.image_endpoint) {
      cfg.image_endpoint = globalConfig.services.image_endpoint;
    }
    if (globalConfig.output?.font_name) {
      cfg.font_name = globalConfig.output.font_name;
    }
    return cfg;
  }, [globalConfig]);

  const generate = useCallback(async (template, fillings, dryRun = false) => {
    setLoading(true);
    setError(null);
    try {
      const payload = {
        template,
        fillings,
        dry_run: dryRun,
      };
      if (!dryRun) {
        payload.output_path = 'report.docx';
      }

      const config = buildConfig();
      if (Object.keys(config).length > 0) {
        payload.config = config;
      }

      const response = await api.post('/generate', payload);
      return response.data;
    } catch (err) {
      const detail = err.response?.data?.detail || err.message;
      setError(detail);
      throw new Error(detail, { cause: err });
    } finally {
      setLoading(false);
    }
  }, [buildConfig]);

  const getHealth = useCallback(async () => {
    try {
      const response = await api.get('/health');
      return response.data;
    } catch {
      return null;
    }
  }, []);

  const getFillers = useCallback(async () => {
    try {
      const response = await api.get('/fillers');
      return response.data?.fillers || [];
    } catch {
      return [];
    }
  }, []);

  const analyzeTemplate = useCallback(async (template) => {
    setLoading(true);
    setError(null);
    try {
      const payload = { template };
      const config = buildConfig();
      if (Object.keys(config).length > 0) {
        payload.config = config;
      }
      const response = await api.post('/analyze-template', payload);
      return response.data;
    } catch (err) {
      const detail = err.response?.data?.detail || err.message;
      setError(detail);
      throw new Error(detail, { cause: err });
    } finally {
      setLoading(false);
    }
  }, [buildConfig]);

  const importTemplate = useCallback(async (file, autoAnalyze = true) => {
    setLoading(true);
    setError(null);
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('auto_analyze', autoAnalyze ? 'true' : 'false');
      const config = buildConfig();
      if (Object.keys(config).length > 0) {
        formData.append('config', JSON.stringify(config));
      }
      const response = await api.post('/import-template', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      return response.data;
    } catch (err) {
      const detail = err.response?.data?.detail || err.message;
      setError(detail);
      throw new Error(detail, { cause: err });
    } finally {
      setLoading(false);
    }
  }, [buildConfig]);

  const saveTemplate = useCallback(async (template, fillings, name) => {
    setLoading(true);
    setError(null);
    try {
      const payload = { template, fillings };
      if (name) payload.name = name;
      const response = await api.post('/templates/save', payload);
      return response.data;
    } catch (err) {
      const detail = err.response?.data?.detail || err.message;
      setError(detail);
      throw new Error(detail, { cause: err });
    } finally {
      setLoading(false);
    }
  }, []);

  const listTemplates = useCallback(async () => {
    try {
      const response = await api.get('/templates');
      return response.data?.templates || [];
    } catch {
      return [];
    }
  }, []);

  const loadTemplate = useCallback(async (filename) => {
    setLoading(true);
    setError(null);
    try {
      const response = await api.get(`/templates/${encodeURIComponent(filename)}`);
      return response.data;
    } catch (err) {
      const detail = err.response?.data?.detail || err.message;
      setError(detail);
      throw new Error(detail, { cause: err });
    } finally {
      setLoading(false);
    }
  }, []);

  const deleteTemplate = useCallback(async (filename) => {
    try {
      await api.delete(`/templates/${encodeURIComponent(filename)}`);
      return true;
    } catch {
      return false;
    }
  }, []);

  return {
    generate, getHealth, getFillers,
    analyzeTemplate, importTemplate,
    saveTemplate, listTemplates, loadTemplate, deleteTemplate,
    loading, error,
  };
}

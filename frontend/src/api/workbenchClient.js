import axios from 'axios';
import { resolveApiBaseUrl } from '../config/runtime.js';

export const workbenchApi = axios.create({
  baseURL: resolveApiBaseUrl(import.meta.env || {}),
  headers: { 'Content-Type': 'application/json' },
  timeout: 120000,
});

function unwrapList(response, key) {
  return response?.data?.[key] ?? [];
}

function withOptionalConfig(template, config) {
  if (!config || Object.keys(config).length === 0) {
    return { template };
  }
  return { template, config };
}

export function createWorkbenchClient(http = workbenchApi) {
  return {
    async listTemplates() {
      return unwrapList(await http.get('/templates'), 'templates');
    },

    async createTemplate(payload) {
      return (await http.post('/templates', payload)).data;
    },

    async getTemplate(templateRef) {
      return (await http.get(`/templates/${encodeURIComponent(String(templateRef))}`)).data;
    },

    async updateTemplate(templateId, payload) {
      return (await http.put(`/templates/${templateId}`, payload)).data;
    },

    async deleteTemplate(templateRef) {
      return (await http.delete(`/templates/${encodeURIComponent(String(templateRef))}`)).data;
    },

    async analyzeTemplate(template, config = {}) {
      return (await http.post('/templates/analyze', withOptionalConfig(template, config))).data;
    },

    async syncWorkbench(payload) {
      return (await http.patch('/api/workbench/sync', payload)).data;
    },

    async validateWorkbench(payload) {
      return (await http.post('/api/validate', payload)).data;
    },

    async analyzeSuggestions(template, config = {}) {
      return (await http.post('/api/analyze/suggestions', { template, config })).data;
    },

    async importTemplate(file, autoAnalyze = true, config = {}) {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('auto_analyze', autoAnalyze ? 'true' : 'false');
      if (config && Object.keys(config).length > 0) {
        formData.append('config', JSON.stringify(config));
      }
      return (
        await http.post('/import-template', formData, {
          headers: { 'Content-Type': 'multipart/form-data' },
        })
      ).data;
    },

    async listProfiles() {
      return unwrapList(await http.get('/profiles'), 'profiles');
    },

    async createProfile(payload) {
      return (await http.post('/profiles', payload)).data;
    },

    async getProfile(profileId) {
      return (await http.get(`/profiles/${profileId}`)).data;
    },

    async updateProfile(profileId, payload) {
      return (await http.put(`/profiles/${profileId}`, payload)).data;
    },

    async deleteProfile(profileId) {
      return (await http.delete(`/profiles/${profileId}`)).data;
    },

    async listRuns() {
      return unwrapList(await http.get('/runs'), 'runs');
    },

    async getRun(runId) {
      return (await http.get(`/runs/${runId}`)).data;
    },

    async createRun(payload) {
      return (await http.post('/runs', payload)).data;
    },

    async deleteRun(runId) {
      return (await http.delete(`/runs/${runId}`)).data;
    },

    async listFillerSchemas() {
      return (await http.get('/fillers/schemas')).data;
    },

    async getFillerSchema(ftype) {
      return (await http.get(`/fillers/${encodeURIComponent(String(ftype))}/schema`)).data;
    },

    downloadFile(path) {
      const baseUrl = http.defaults.baseURL || '';
      const encodedPath = encodeURIComponent(path).replace(/%2F/g, '/');
      return `${baseUrl}/download/${encodedPath}`;
    },
  };
}

export const workbenchClient = createWorkbenchClient(workbenchApi);

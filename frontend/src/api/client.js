import axios from 'axios';
import { resolveApiBaseUrl } from '../config/runtime.js';

const http = axios.create({
  baseURL: resolveApiBaseUrl(import.meta.env || {}),
  headers: { 'Content-Type': 'application/json' },
  timeout: 120000,
});

export const api = {
  // Templates
  listTemplates: () => http.get('/templates').then(r => r.data.templates || []),
  getTemplate: (id) => http.get(`/templates/${id}`).then(r => r.data),
  createTemplate: (payload) => http.post('/templates', payload).then(r => r.data),
  updateTemplate: (id, payload) => http.put(`/templates/${id}`, payload).then(r => r.data),
  deleteTemplate: (id) => http.delete(`/templates/${id}`).then(r => r.data),
  syncWorkbench: (payload) => http.patch('/api/workbench/sync', payload).then(r => r.data),

  // Tools
  analyze: (template, config) => http.post('/api/analyze', { template, config }).then(r => r.data),
  analyzeUpload: (file, config) => {
    const fd = new FormData();
    fd.append('file', file);
    if (config) fd.append('config', JSON.stringify(config));
    return http.post('/api/analyze/upload', fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }).then(r => r.data);
  },
  compile: (template, config) => http.post('/api/compile', { template, config }).then(r => r.data),
  validate: (payload) => http.post('/api/validate', payload).then(r => r.data),
  analyzeSuggestions: (template, config) => http.post('/api/analyze/suggestions', { template, config }).then(r => r.data),

  // Settings
  getSettings: () => http.get('/api/settings').then(r => r.data),
  updateSettings: (settings) => http.put('/api/settings', settings).then(r => r.data),

  // Runs
  listRuns: () => http.get('/runs').then(r => r.data.runs || []),
  getRun: (id) => http.get(`/runs/${id}`).then(r => r.data),
  createRun: (payload) => http.post('/runs', payload).then(r => r.data),
  retryRun: (id) => http.post(`/runs/${id}/retry`).then(r => r.data),
  deleteRun: (id) => http.delete(`/runs/${id}`).then(r => r.data),

  // Fillers
  listFillerSchemas: () => http.get('/fillers/schemas').then(r => r.data),

  // Download
  downloadUrl: (path) => {
    const base = http.defaults.baseURL || '';
    return `${base}/download/${encodeURIComponent(path).replace(/%2F/g, '/')}`;
  },
};

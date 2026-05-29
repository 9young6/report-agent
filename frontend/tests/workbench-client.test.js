import assert from 'node:assert/strict';
import test from 'node:test';

let workbenchClientModule;

try {
  workbenchClientModule = await import('../src/api/workbenchClient.js');
} catch {
  workbenchClientModule = {};
}

const { createWorkbenchClient } = workbenchClientModule;

function createFakeHttp() {
  const calls = [];
  const http = {
    calls,
    async get(path) {
      calls.push({ method: 'get', path });
      if (path === '/templates') {
        return { data: { templates: [] } };
      }
      if (path === '/profiles') {
        return { data: { profiles: [] } };
      }
      if (path === '/runs') {
        return { data: { runs: [] } };
      }
      return { data: {} };
    },
    async post(path, payload) {
      calls.push({ method: 'post', path, payload });
      return { data: payload ?? {} };
    },
    async patch(path, payload) {
      calls.push({ method: 'patch', path, payload });
      return { data: payload ?? {} };
    },
    async put(path, payload) {
      calls.push({ method: 'put', path, payload });
      return { data: payload ?? {} };
    },
    async delete(path) {
      calls.push({ method: 'delete', path });
      return { data: {} };
    },
  };
  return http;
}

test('template CRUD uses /templates resource endpoints', async () => {
  assert.equal(typeof createWorkbenchClient, 'function');

  const http = createFakeHttp();
  const client = createWorkbenchClient(http);
  const payload = {
    name: 'Quarterly Report',
    markdown_source: '# Report',
    fillings: {},
    example_params: { company: 'Acme' },
    note: 'note',
  };

  await client.listTemplates();
  await client.createTemplate(payload);
  await client.getTemplate(7);
  await client.updateTemplate(7, payload);
  await client.deleteTemplate(7);

  assert.deepEqual(http.calls, [
    { method: 'get', path: '/templates' },
    { method: 'post', path: '/templates', payload },
    { method: 'get', path: '/templates/7' },
    { method: 'put', path: '/templates/7', payload },
    { method: 'delete', path: '/templates/7' },
  ]);
});

test('profile CRUD uses /profiles resource endpoints', async () => {
  assert.equal(typeof createWorkbenchClient, 'function');

  const http = createFakeHttp();
  const client = createWorkbenchClient(http);
  const payload = {
    name: 'Mock LLM',
    type: 'llm',
    config: { mock_mode: true },
  };

  await client.listProfiles();
  await client.createProfile(payload);
  await client.getProfile(3);
  await client.updateProfile(3, payload);
  await client.deleteProfile(3);

  assert.deepEqual(http.calls, [
    { method: 'get', path: '/profiles' },
    { method: 'post', path: '/profiles', payload },
    { method: 'get', path: '/profiles/3' },
    { method: 'put', path: '/profiles/3', payload },
    { method: 'delete', path: '/profiles/3' },
  ]);
});

test('run creation posts to /runs and analyze uses /templates/analyze', async () => {
  assert.equal(typeof createWorkbenchClient, 'function');

  const http = createFakeHttp();
  const client = createWorkbenchClient(http);
  const runPayload = {
    mode: 'dry_run',
    template: {
      name: 'Draft',
      markdown_source: '# Draft',
      fillings: {},
      example_params: {},
      note: null,
    },
    profile_ids: [11],
    input_params: { company: 'Acme' },
  };
  const analyzePayload = {
    template: '# Draft',
    config: { mock_mode: true },
  };

  await client.createRun(runPayload);
  await client.listRuns();
  await client.getRun(5);
  await client.analyzeTemplate(analyzePayload.template, analyzePayload.config);

  assert.deepEqual(http.calls, [
    { method: 'post', path: '/runs', payload: runPayload },
    { method: 'get', path: '/runs' },
    { method: 'get', path: '/runs/5' },
    { method: 'post', path: '/templates/analyze', payload: analyzePayload },
  ]);
});

test('sync, validate, and suggestion endpoints use the workbench API surface', async () => {
  assert.equal(typeof createWorkbenchClient, 'function');

  const http = createFakeHttp();
  const client = createWorkbenchClient(http);
  const syncPayload = {
    draft: {
      name: 'Draft',
      markdown_source: '# Draft',
      fillings: {},
      example_params: {},
      note: null,
    },
    settings: { mock_mode: true },
  };
  const validatePayload = {
    mode: 'generate',
    template: {
      name: 'Draft',
      markdown_source: '# Draft',
      fillings: {},
      example_params: {},
      note: null,
    },
  };
  const suggestionPayload = {
    template: '# Draft',
    config: { mock_mode: true },
  };

  await client.syncWorkbench(syncPayload);
  await client.validateWorkbench(validatePayload);
  await client.analyzeSuggestions(suggestionPayload.template, suggestionPayload.config);

  assert.deepEqual(http.calls, [
    { method: 'patch', path: '/api/workbench/sync', payload: syncPayload },
    { method: 'post', path: '/api/validate', payload: validatePayload },
    { method: 'post', path: '/api/analyze/suggestions', payload: suggestionPayload },
  ]);
});

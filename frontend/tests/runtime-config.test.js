import assert from 'node:assert/strict';
import test from 'node:test';

let runtimeConfigModule;

try {
  runtimeConfigModule = await import('../src/config/runtime.js');
} catch {
  runtimeConfigModule = {};
}

const { resolveApiBaseUrl, resolveApiProxyTarget } = runtimeConfigModule;

test('resolveApiBaseUrl falls back to same-origin runtime paths and respects explicit env overrides', () => {
  assert.equal(typeof resolveApiBaseUrl, 'function');
  assert.equal(resolveApiBaseUrl({}), '');
  assert.equal(resolveApiBaseUrl({ VITE_API_BASE_URL: 'http://127.0.0.1:8001' }), 'http://127.0.0.1:8001');
});

test('resolveApiProxyTarget falls back to localhost:8000 and can be redirected', () => {
  assert.equal(typeof resolveApiProxyTarget, 'function');
  assert.equal(resolveApiProxyTarget({}), 'http://localhost:8000');
  assert.equal(resolveApiProxyTarget({ VITE_API_PROXY_TARGET: 'http://127.0.0.1:8001' }), 'http://127.0.0.1:8001');
});

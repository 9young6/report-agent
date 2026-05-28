export function resolveApiBaseUrl(env = {}) {
  return env.VITE_API_BASE_URL || '/api';
}

export function resolveApiProxyTarget(env = {}) {
  return env.VITE_API_PROXY_TARGET || 'http://localhost:8000';
}

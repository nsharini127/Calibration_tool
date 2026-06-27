const BASE = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000'

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.detail || `HTTP ${res.status}`)
  }
  if (res.status === 204) return null
  return res.json()
}

export const api = {
  listPredictions: () => request('/predictions'),

  createPrediction: (data) =>
    request('/predictions', { method: 'POST', body: JSON.stringify(data) }),

  resolvePrediction: (id, outcome) =>
    request(`/predictions/${id}/resolve`, {
      method: 'PATCH',
      body: JSON.stringify({ outcome }),
    }),

  deletePrediction: (id) =>
    request(`/predictions/${id}`, { method: 'DELETE' }),

  getAnalytics: () => request('/analytics'),

  getAnalyticsByCategory: () => request('/analytics/by-category'),

  evaluateModel: async (formData) => {
    // Cannot use request() here — browser must set Content-Type with multipart boundary.
    const res = await fetch(`${BASE}/evaluate`, { method: 'POST', body: formData })
    if (!res.ok) {
      const body = await res.json().catch(() => ({}))
      throw new Error(body.detail || `HTTP ${res.status}`)
    }
    return res.json()
  },
}

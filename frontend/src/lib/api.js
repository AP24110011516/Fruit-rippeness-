const API_BASE =
  import.meta.env.VITE_API_BASE_URL ||
  window.location.origin

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, options)
  const payload = await response.json()

  if (!response.ok) {
    throw new Error(payload.detail || payload.error || 'Request failed')
  }

  return payload
}

export const api = {
  baseUrl: API_BASE,
  weather: (latitude, longitude) =>
    request('/weather', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ latitude, longitude }),
    }),
  predict: (payload) =>
    request('/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  analyzeImage: (file, fruitType) => {
    const formData = new FormData()
    formData.append('file', file)
    if (fruitType) {
      formData.append('fruitType', fruitType)
    }
    return request('/image-analyze', { method: 'POST', body: formData })
  },
  chat: (payload) =>
    request('/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  getHistory: () => request('/history'),
}

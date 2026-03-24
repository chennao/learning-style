const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/v1';

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  });

  const contentType = response.headers.get('content-type') || '';
  const payload = contentType.includes('application/json') ? await response.json() : await response.text();

  if (!response.ok) {
    const error = new Error(payload?.detail || payload?.message || '请求失败');
    error.payload = payload;
    throw error;
  }

  return payload;
}

export function createSession() {
  return request('/sessions/', {
    method: 'POST',
    body: JSON.stringify({
      consent_given: true,
      anonymous: true,
    }),
  });
}

export function fetchQuestionnaire() {
  return request('/questionnaire/');
}

export function submitAssessment(sessionId, answers) {
  return request(`/sessions/${sessionId}/submit/`, {
    method: 'POST',
    body: JSON.stringify({ answers }),
  });
}

export function fetchResult(token) {
  return request(`/results/${token}/`);
}

export function trackEvents(sessionId, events) {
  // Analytics must never block the main user flow, so failures are swallowed by design.
  return request('/events/', {
    method: 'POST',
    body: JSON.stringify({
      session_id: sessionId,
      events,
    }),
  }).catch(() => undefined);
}

export function buildPdfUrl(token) {
  return `${API_BASE_URL}/results/${token}/pdf/`;
}

export { API_BASE_URL };

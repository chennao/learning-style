const SESSION_KEY = 'learn-style-current-session';

export function loadCurrentSession() {
  const raw = window.localStorage.getItem(SESSION_KEY);
  return raw ? JSON.parse(raw) : null;
}

export function saveCurrentSession(data) {
  window.localStorage.setItem(SESSION_KEY, JSON.stringify(data));
}

export function clearCurrentSession() {
  window.localStorage.removeItem(SESSION_KEY);
}

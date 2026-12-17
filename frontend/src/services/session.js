// Stores the signed-in session ({ token, user }) in localStorage.
// Note: an httpOnly cookie would be safer against XSS; localStorage keeps this
// hackathon build simple and is documented as a future improvement.

const SESSION_KEY = 'wintercare.session'
export const SESSION_EXPIRED_EVENT = 'wintercare:session-expired'

export function getSession() {
  try {
    return JSON.parse(localStorage.getItem(SESSION_KEY))
  } catch {
    return null
  }
}

export function getToken() {
  return getSession()?.token ?? null
}

export function saveSession(token, user) {
  localStorage.setItem(SESSION_KEY, JSON.stringify({ token, user }))
}

export function saveUser(user) {
  const session = getSession()
  if (session?.token) saveSession(session.token, user)
}

export function clearSession() {
  localStorage.removeItem(SESSION_KEY)
}

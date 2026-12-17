import api from './api'
import { clearSession, getSession, saveSession, saveUser } from './session'

// Demo accounts created by the backend seed script (python -m app.seed --reset).
export const DEMO_PASSWORD = 'WinterCare@2026'

export const DEMO_ACCOUNTS = [
  { role: 'donor', email: 'donor@wintercare.demo' },
  { role: 'volunteer', email: 'volunteer@wintercare.demo' },
  { role: 'organization', email: 'ngo@wintercare.demo' },
  { role: 'admin', email: 'admin@wintercare.demo' },
]

/** The signed-in user from the stored session, or null (a session without a token is ignored). */
export function getStoredUser() {
  const session = getSession()
  return session?.token ? session.user : null
}

export async function login({ email, password }) {
  const { data } = await api.post('/auth/login', { email, password })
  saveSession(data.access_token, data.user)
  return data.user
}

export async function register({ name, email, password, role, organizationName, city }) {
  const payload = { full_name: name, email, password, role }
  if (role === 'organization') {
    payload.organization_name = organizationName
    payload.city = city
  }
  const { data } = await api.post('/auth/register', payload)
  saveSession(data.access_token, data.user)
  return data.user
}

/** Re-read the signed-in user from the server (e.g. after an organization is verified). */
export async function fetchCurrentUser() {
  const { data } = await api.get('/auth/me')
  saveUser(data)
  return data
}

export function logout() {
  clearSession()
}

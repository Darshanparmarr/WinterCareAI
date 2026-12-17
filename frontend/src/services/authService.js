// -----------------------------------------------------------------------------
// PHASE 2 PREVIEW IMPLEMENTATION (no backend yet)
//
// Keeps a demo session in localStorage so the UI and role-based navigation can be
// built and reviewed. In Phase 3 the bodies of login/register/logout are replaced by
// calls to the FastAPI /api/auth endpoints; the function signatures stay the same,
// so no page or component needs to change.
// -----------------------------------------------------------------------------

const SESSION_KEY = 'wintercare.session'

// Demo accounts for reviewing each role. Phase 3 seeds the same accounts in the database.
export const DEMO_PASSWORD = 'WinterCare@2026'

export const DEMO_ACCOUNTS = [
  { role: 'donor', name: 'Priya Mehta', email: 'donor@wintercare.demo' },
  { role: 'volunteer', name: 'Rohan Verma', email: 'volunteer@wintercare.demo' },
  { role: 'organization', name: 'Kavya Nair', organizationName: 'Snowline Relief Collective', email: 'ngo@wintercare.demo' },
  { role: 'admin', name: 'Asha Iyer', email: 'admin@wintercare.demo' },
]

function wait(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

function saveSession(user) {
  localStorage.setItem(SESSION_KEY, JSON.stringify({ user }))
  return user
}

/** Return the signed-in user from the stored session, or null. */
export function getStoredUser() {
  try {
    return JSON.parse(localStorage.getItem(SESSION_KEY))?.user ?? null
  } catch {
    return null
  }
}

/** Sign in. Resolves to the user object, or throws an Error with a user-facing message. */
export async function login({ email, password }) {
  await wait(350)
  const account = DEMO_ACCOUNTS.find((a) => a.email === email.trim().toLowerCase())
  if (!account || password !== DEMO_PASSWORD) {
    throw new Error('Incorrect email or password.')
  }
  return saveSession({ id: account.email, ...account })
}

/** Create an account and sign in. Resolves to the new user object. */
export async function register({ name, email, role, organizationName }) {
  await wait(450)
  return saveSession({
    id: email.trim().toLowerCase(),
    name: name.trim(),
    email: email.trim().toLowerCase(),
    role,
    ...(role === 'organization' && { organizationName: organizationName.trim() }),
  })
}

export function logout() {
  localStorage.removeItem(SESSION_KEY)
}

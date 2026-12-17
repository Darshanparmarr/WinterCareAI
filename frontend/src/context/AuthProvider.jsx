import { useCallback, useEffect, useMemo, useState } from 'react'
import * as authService from '../services/authService'
import { SESSION_EXPIRED_EVENT } from '../services/session'
import { AuthContext } from './auth-context'

/** Makes the signed-in user and auth actions available to the whole app via useAuth(). */
export default function AuthProvider({ children }) {
  const [user, setUser] = useState(() => authService.getStoredUser())
  const [notice, setNotice] = useState('')
  // True after the user deliberately logs out: the next login then starts at the dashboard
  // rather than returning to the previous user's page (which an expired session does).
  const [signedOut, setSignedOut] = useState(false)

  // The API client fires this event when the server rejects our token.
  useEffect(() => {
    const onExpired = () => {
      setSignedOut(false)
      setUser(null)
      setNotice('Your session has ended. Please log in again.')
    }
    window.addEventListener(SESSION_EXPIRED_EVENT, onExpired)
    return () => window.removeEventListener(SESSION_EXPIRED_EVENT, onExpired)
  }, [])

  const refreshUser = useCallback(async () => {
    try {
      setUser(await authService.fetchCurrentUser())
    } catch {
      // 401 is handled by the session-expired event; network errors keep the cached user.
    }
  }, [])

  // On page load, refresh the stored user from the server (role, verification, active status).
  useEffect(() => {
    if (!authService.getStoredUser()) return
    authService
      .fetchCurrentUser()
      .then(setUser)
      .catch(() => {}) // 401 -> session-expired event; network errors keep the cached user
  }, [])

  const login = useCallback(async (credentials) => {
    const signedIn = await authService.login(credentials)
    setNotice('')
    setUser(signedIn)
    return signedIn
  }, [])

  const register = useCallback(async (details) => {
    const created = await authService.register(details)
    setNotice('')
    setUser(created)
    return created
  }, [])

  // The route guard (RequireAuth) then redirects to /login: one redirect, no race.
  const logout = useCallback(() => {
    authService.logout()
    setNotice('')
    setSignedOut(true)
    setUser(null)
  }, [])

  const value = useMemo(
    () => ({ user, isAuthenticated: Boolean(user), signedOut, notice, login, register, logout, refreshUser }),
    [user, signedOut, notice, login, register, logout, refreshUser],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

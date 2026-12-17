import { useCallback, useMemo, useState } from 'react'
import * as authService from '../services/authService'
import { AuthContext } from './auth-context'

/** Makes the signed-in user and auth actions available to the whole app via useAuth(). */
export default function AuthProvider({ children }) {
  const [user, setUser] = useState(() => authService.getStoredUser())

  const login = useCallback(async (credentials) => {
    const signedIn = await authService.login(credentials)
    setUser(signedIn)
    return signedIn
  }, [])

  const register = useCallback(async (details) => {
    const created = await authService.register(details)
    setUser(created)
    return created
  }, [])

  const logout = useCallback(() => {
    authService.logout()
    setUser(null)
  }, [])

  const value = useMemo(
    () => ({ user, isAuthenticated: Boolean(user), login, register, logout }),
    [user, login, register, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

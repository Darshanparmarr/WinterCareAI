import { createContext } from 'react'

// Holds { user, isAuthenticated, login, register, logout }. Provided by <AuthProvider>.
export const AuthContext = createContext(null)

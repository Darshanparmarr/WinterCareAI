import { Navigate, useLocation } from 'react-router'
import { useAuth } from '../hooks/useAuth'

/**
 * Route guard. Redirects signed-out visitors to /login, and users without one of
 * `roles` to their dashboard. This is a UX convenience only: the backend enforces
 * the same permissions on every API call (Phase 3).
 */
export default function RequireAuth({ roles, children }) {
  const { user } = useAuth()
  const location = useLocation()

  if (!user) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }
  if (roles && !roles.includes(user.role)) {
    return <Navigate to="/app" replace />
  }
  return children
}

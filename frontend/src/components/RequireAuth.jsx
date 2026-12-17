import { Navigate, useLocation } from 'react-router'
import { useAuth } from '../hooks/useAuth'

/**
 * Route guard. Redirects signed-out visitors to /login, and users without one of
 * `roles` to their dashboard. This is a UX convenience only: the backend enforces
 * the same permissions on every API call (Phase 3).
 */
export default function RequireAuth({ roles, children }) {
  const { user, signedOut } = useAuth()
  const location = useLocation()

  if (!user) {
    // Remember the page only when the visit was interrupted (not signed in yet, or the
    // session expired), never after a deliberate logout.
    return <Navigate to="/login" replace state={signedOut ? null : { from: location.pathname }} />
  }
  if (roles && !roles.includes(user.role)) {
    return <Navigate to="/app" replace />
  }
  return children
}

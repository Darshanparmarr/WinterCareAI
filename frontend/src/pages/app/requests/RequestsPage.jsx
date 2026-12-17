import { useAuth } from '../../../hooks/useAuth'
import AdminRequests from './AdminRequests'
import OrganizationRequests from './OrganizationRequests'

/** /app/requests - organizations manage their requests; admins review everyone's. */
export default function RequestsPage() {
  const { user } = useAuth()
  return user.role === 'admin' ? <AdminRequests /> : <OrganizationRequests />
}

import { useAuth } from '../../../hooks/useAuth'
import AdminMatching from './AdminMatching'
import OrganizationMatches from './OrganizationMatches'

/** /app/matching - admins review and approve AI recommendations; organizations follow theirs. */
export default function MatchingPage() {
  const { user } = useAuth()
  return user.role === 'admin' ? <AdminMatching /> : <OrganizationMatches />
}

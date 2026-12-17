import { useAuth } from '../../../hooks/useAuth'
import AdminDonations from './AdminDonations'
import DonorDonations from './DonorDonations'

/** /app/donations - donors manage their own donations; admins review everyone's. */
export default function DonationsPage() {
  const { user } = useAuth()
  return user.role === 'admin' ? <AdminDonations /> : <DonorDonations />
}

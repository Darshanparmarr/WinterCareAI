import { HandHeart } from 'lucide-react'
import { useState } from 'react'
import ClassificationCheck from '../../../components/ai/ClassificationCheck'
import ItemChips from '../../../components/app/ItemChips'
import ReasonDialog from '../../../components/app/ReasonDialog'
import Alert from '../../../components/ui/Alert'
import Button from '../../../components/ui/Button'
import EmptyState from '../../../components/ui/EmptyState'
import FilterTabs from '../../../components/ui/FilterTabs'
import PageHeader from '../../../components/ui/PageHeader'
import StatusBadge from '../../../components/ui/StatusBadge'
import { Table, Td, Th } from '../../../components/ui/Table'
import { useApiResource } from '../../../hooks/useApiResource'
import { approveDonation, listDonations, rejectDonation } from '../../../services/donationService'
import { getErrorMessage } from '../../../utils/errors'
import { formatDate } from '../../../utils/format'

const FILTERS = [
  { value: 'PENDING', label: 'Awaiting review', empty: 'All caught up: no donations are waiting for review.' },
  { value: 'APPROVED', label: 'Approved', empty: 'No donations have been approved yet.' },
  { value: 'REJECTED', label: 'Rejected', empty: 'No donations have been rejected.' },
  { value: 'ALL', label: 'All', empty: 'No donations have been submitted yet.' },
]

export default function AdminDonations() {
  const { data, error, loading, reload } = useApiResource(() => listDonations(), 'admin-donations')
  const [filter, setFilter] = useState('PENDING')
  const [busyId, setBusyId] = useState(null)
  const [feedback, setFeedback] = useState(null)
  const [rejectTarget, setRejectTarget] = useState(null)

  const donations = data ?? []
  const visible = filter === 'ALL' ? donations : donations.filter((d) => d.status === filter)
  const tabs = FILTERS.map((tab) => ({
    ...tab,
    count: tab.value === 'ALL' ? donations.length : donations.filter((d) => d.status === tab.value).length,
  }))

  async function approve(donation) {
    setBusyId(donation.id)
    setFeedback(null)
    try {
      await approveDonation(donation.id)
      setFeedback({
        tone: 'success',
        text: `Donation #${donation.id} approved - ${donation.total_quantity} items added to inventory.`,
      })
      reload()
    } catch (err) {
      setFeedback({ tone: 'error', text: getErrorMessage(err) })
    } finally {
      setBusyId(null)
    }
  }

  return (
    <>
      <PageHeader
        title="Donations"
        description="Review incoming donations. Approved items enter inventory and become available for AI matching."
      />

      <div className="mt-6 space-y-4">
        {feedback && (
          <Alert tone={feedback.tone} onDismiss={() => setFeedback(null)}>
            {feedback.text}
          </Alert>
        )}
        {error && <Alert tone="error">{getErrorMessage(error)}</Alert>}
        <FilterTabs tabs={tabs} value={filter} onChange={setFilter} label="Filter donations by status" />
      </div>

      {loading && !data ? (
        <p className="mt-6 text-sm text-charcoal-500">Loading donations…</p>
      ) : visible.length === 0 ? (
        <EmptyState className="mt-6" icon={HandHeart} title="Nothing here" description={FILTERS.find((f) => f.value === filter)?.empty} />
      ) : (
        <Table caption="Donations" className="mt-6">
          <thead>
            <tr>
              <Th>Donation</Th>
              <Th>Donor</Th>
              <Th>Items</Th>
              <Th>Pickup</Th>
              <Th>Submitted</Th>
              <Th>Status</Th>
              <Th className="text-right">Actions</Th>
            </tr>
          </thead>
          <tbody>
            {visible.map((donation) => (
              <tr key={donation.id}>
                <Td className="max-w-64">
                  <p className="font-semibold text-charcoal-900">#{donation.id}</p>
                  <p className="mt-0.5 line-clamp-2 text-xs text-charcoal-500">{donation.description}</p>
                </Td>
                <Td className="whitespace-nowrap">
                  <p className="text-charcoal-900">{donation.donor.full_name}</p>
                  <p className="text-xs text-charcoal-500">{donation.donor.email}</p>
                </Td>
                <Td className="min-w-56">
                  <ItemChips items={donation.items} />
                  {donation.status === 'PENDING' && (
                    <ClassificationCheck classification={donation.ai_classification} className="mt-2" />
                  )}
                </Td>
                <Td>{donation.pickup_city}</Td>
                <Td className="whitespace-nowrap">{formatDate(donation.created_at)}</Td>
                <Td>
                  <StatusBadge status={donation.status} />
                  {donation.rejection_reason && (
                    <p className="mt-1 max-w-48 text-xs text-charcoal-500">{donation.rejection_reason}</p>
                  )}
                </Td>
                <Td className="text-right whitespace-nowrap">
                  {donation.status === 'PENDING' ? (
                    <div className="inline-flex gap-2">
                      <Button size="sm" onClick={() => approve(donation)} disabled={busyId === donation.id}>
                        {busyId === donation.id ? 'Approving…' : 'Approve'}
                      </Button>
                      <Button size="sm" variant="secondary" onClick={() => setRejectTarget(donation)}>
                        Reject
                      </Button>
                    </div>
                  ) : (
                    <span className="text-xs text-charcoal-400">No action needed</span>
                  )}
                </Td>
              </tr>
            ))}
          </tbody>
        </Table>
      )}

      <ReasonDialog
        open={Boolean(rejectTarget)}
        onClose={() => setRejectTarget(null)}
        title={rejectTarget ? `Reject donation #${rejectTarget.id}?` : ''}
        description="The donor will see your reason."
        confirmLabel="Reject donation"
        onSubmit={async (reason) => {
          await rejectDonation(rejectTarget.id, reason)
          setFeedback({ tone: 'success', text: `Donation #${rejectTarget.id} was rejected.` })
          reload()
        }}
      />
    </>
  )
}

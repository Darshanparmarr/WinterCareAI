import { ClipboardList } from 'lucide-react'
import { useState } from 'react'
import PriorityBadge from '../../../components/ai/PriorityBadge'
import PriorityDetails from '../../../components/ai/PriorityDetails'
import ColdWaveBadge from '../../../components/weather/ColdWaveBadge'
import ItemChips from '../../../components/app/ItemChips'
import ReasonDialog from '../../../components/app/ReasonDialog'
import Alert from '../../../components/ui/Alert'
import Button from '../../../components/ui/Button'
import EmptyState from '../../../components/ui/EmptyState'
import FilterTabs from '../../../components/ui/FilterTabs'
import PageHeader from '../../../components/ui/PageHeader'
import StatusBadge, { UrgencyBadge } from '../../../components/ui/StatusBadge'
import { Table, Td, Th } from '../../../components/ui/Table'
import { useApiResource } from '../../../hooks/useApiResource'
import { approveRequest, listRequests, rejectRequest, startReview } from '../../../services/requestService'
import { getErrorMessage } from '../../../utils/errors'
import { formatDate } from '../../../utils/format'

const FILTERS = [
  { value: 'SUBMITTED', label: 'New', empty: 'All caught up: no new requests to review.' },
  { value: 'UNDER_REVIEW', label: 'Under review', empty: 'No requests are under review right now.' },
  { value: 'APPROVED', label: 'Approved', empty: 'No approved requests are waiting for matching.' },
  { value: 'ALL', label: 'All', empty: 'No relief requests have been submitted yet.' },
]

export default function AdminRequests() {
  const { data, error, loading, reload } = useApiResource(() => listRequests(), 'admin-requests')
  const [filter, setFilter] = useState('SUBMITTED')
  const [busyId, setBusyId] = useState(null)
  const [feedback, setFeedback] = useState(null)
  const [rejectTarget, setRejectTarget] = useState(null)

  const requests = data ?? []
  // Highest AI priority first, so the most urgent requests are reviewed first.
  const visible = (filter === 'ALL' ? requests : requests.filter((r) => r.status === filter)).toSorted(
    (a, b) => (b.ai_priority_score ?? 0) - (a.ai_priority_score ?? 0) || a.id - b.id,
  )
  const tabs = FILTERS.map((tab) => ({
    ...tab,
    count: tab.value === 'ALL' ? requests.length : requests.filter((r) => r.status === tab.value).length,
  }))

  async function run(request, action, message) {
    setBusyId(request.id)
    setFeedback(null)
    try {
      await action(request.id)
      setFeedback({ tone: 'success', text: message })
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
        title="Relief requests"
        description="Review what organizations need. Approved requests become eligible for AI matching."
      />

      <div className="mt-6 space-y-4">
        {feedback && (
          <Alert tone={feedback.tone} onDismiss={() => setFeedback(null)}>
            {feedback.text}
          </Alert>
        )}
        {error && <Alert tone="error">{getErrorMessage(error)}</Alert>}
        <FilterTabs tabs={tabs} value={filter} onChange={setFilter} label="Filter requests by status" />
      </div>

      {loading && !data ? (
        <p className="mt-6 text-sm text-charcoal-500">Loading requests…</p>
      ) : visible.length === 0 ? (
        <EmptyState className="mt-6" icon={ClipboardList} title="Nothing here" description={FILTERS.find((f) => f.value === filter)?.empty} />
      ) : (
        <Table caption="Relief requests" className="mt-6">
          <thead>
            <tr>
              <Th>Request</Th>
              <Th>Urgency</Th>
              <Th>AI priority</Th>
              <Th>Items requested</Th>
              <Th>City</Th>
              <Th>Submitted</Th>
              <Th>Status</Th>
              <Th className="text-right">Actions</Th>
            </tr>
          </thead>
          <tbody>
            {visible.map((request) => {
              const busy = busyId === request.id
              return (
                <tr key={request.id}>
                  <Td className="min-w-56 max-w-72">
                    <p className="font-semibold text-charcoal-900">
                      #{request.id} {request.title}
                    </p>
                    <p className="mt-0.5 text-xs text-charcoal-500">
                      {request.organization.name}
                      {request.people_affected ? ` · ${request.people_affected} people` : ''}
                    </p>
                    <details className="mt-1 text-xs">
                      <summary className="cursor-pointer font-medium text-orange-700 hover:text-orange-800">
                        Read the description
                      </summary>
                      <p className="mt-1 whitespace-pre-line text-charcoal-700">{request.description}</p>
                    </details>
                  </Td>
                  <Td className="whitespace-nowrap">
                    <UrgencyBadge urgency={request.urgency} />
                  </Td>
                  <Td className="min-w-64">
                    <PriorityBadge score={request.ai_priority_score} level={request.ai_priority_level} />
                    <ColdWaveBadge outlook={request.ai_priority_factors?.cold_outlook} showDates={false} className="mt-1.5" />
                    <PriorityDetails priority={request.ai_priority_factors} className="mt-2" />
                  </Td>
                  <Td className="min-w-52">
                    <ItemChips
                      items={request.items.map((i) => ({ id: i.id, category: i.category, quantity: i.quantity_requested }))}
                    />
                  </Td>
                  <Td>{request.city}</Td>
                  <Td className="whitespace-nowrap">{formatDate(request.created_at)}</Td>
                  <Td>
                    <StatusBadge status={request.status} />
                    {request.rejection_reason && (
                      <p className="mt-1 max-w-48 text-xs text-charcoal-500">{request.rejection_reason}</p>
                    )}
                  </Td>
                  <Td className="text-right whitespace-nowrap">
                    <div className="inline-flex gap-2">
                      {request.status === 'SUBMITTED' && (
                        <Button
                          size="sm"
                          variant="dark"
                          disabled={busy}
                          onClick={() => run(request, startReview, `Request #${request.id} is now under review.`)}
                        >
                          Start review
                        </Button>
                      )}
                      {request.status === 'UNDER_REVIEW' && (
                        <Button
                          size="sm"
                          disabled={busy}
                          onClick={() =>
                            run(request, approveRequest, `Request #${request.id} approved and ready for AI matching.`)
                          }
                        >
                          Approve
                        </Button>
                      )}
                      {['SUBMITTED', 'UNDER_REVIEW'].includes(request.status) ? (
                        <Button size="sm" variant="secondary" disabled={busy} onClick={() => setRejectTarget(request)}>
                          Reject
                        </Button>
                      ) : (
                        <span className="text-xs text-charcoal-400">No action needed</span>
                      )}
                    </div>
                  </Td>
                </tr>
              )
            })}
          </tbody>
        </Table>
      )}

      <ReasonDialog
        open={Boolean(rejectTarget)}
        onClose={() => setRejectTarget(null)}
        title={rejectTarget ? `Reject request #${rejectTarget.id}?` : ''}
        description="The organization will see your reason."
        confirmLabel="Reject request"
        onSubmit={async (reason) => {
          await rejectRequest(rejectTarget.id, reason)
          setFeedback({ tone: 'success', text: `Request #${rejectTarget.id} was rejected.` })
          reload()
        }}
      />
    </>
  )
}

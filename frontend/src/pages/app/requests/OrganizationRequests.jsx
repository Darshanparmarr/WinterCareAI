import { ClipboardList, MapPin, Plus, Users } from 'lucide-react'
import { useState } from 'react'
import ConfirmDialog from '../../../components/app/ConfirmDialog'
import RequestItemProgress from '../../../components/app/RequestItemProgress'
import Alert from '../../../components/ui/Alert'
import Button from '../../../components/ui/Button'
import Card from '../../../components/ui/Card'
import EmptyState from '../../../components/ui/EmptyState'
import Modal from '../../../components/ui/Modal'
import PageHeader from '../../../components/ui/PageHeader'
import StatTile from '../../../components/ui/StatTile'
import StatusBadge, { UrgencyBadge } from '../../../components/ui/StatusBadge'
import { useApiResource } from '../../../hooks/useApiResource'
import { useAuth } from '../../../hooks/useAuth'
import { cancelRequest, listRequests } from '../../../services/requestService'
import { getErrorMessage } from '../../../utils/errors'
import { formatDate } from '../../../utils/format'
import RequestForm from './RequestForm'

const CLOSED = ['FULFILLED', 'REJECTED', 'CANCELLED']

function RequestCard({ request, onCancel }) {
  const canCancel =
    ['SUBMITTED', 'UNDER_REVIEW', 'APPROVED'].includes(request.status) &&
    request.items.every((item) => item.quantity_allocated === 0)

  return (
    <Card as="li" className="p-5 sm:p-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-charcoal-500">
            <span className="font-semibold text-charcoal-700">Request #{request.id}</span>
            <span>{formatDate(request.created_at)}</span>
            <span className="inline-flex items-center gap-1">
              <MapPin className="size-3" aria-hidden="true" />
              {request.city}
            </span>
            {request.people_affected && (
              <span className="inline-flex items-center gap-1">
                <Users className="size-3" aria-hidden="true" />
                {request.people_affected} people
              </span>
            )}
          </p>
          <h3 className="mt-1.5 font-semibold text-charcoal-900">{request.title}</h3>
          <p className="mt-1 text-sm whitespace-pre-line text-charcoal-500">{request.description}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <UrgencyBadge urgency={request.urgency} />
          <StatusBadge status={request.status} />
        </div>
      </div>

      <div className="mt-5">
        <RequestItemProgress items={request.items} />
      </div>

      {request.status === 'REJECTED' && (
        <div className="mt-4 rounded-xl bg-red-50 px-4 py-3 text-sm text-red-800">
          <span className="font-semibold">Not approved: </span>
          {request.rejection_reason}
        </div>
      )}

      {canCancel && (
        <div className="mt-4 flex justify-end border-t border-cream-200 pt-3">
          <Button variant="ghost" size="sm" onClick={() => onCancel(request)}>
            Cancel request
          </Button>
        </div>
      )}
    </Card>
  )
}

export default function OrganizationRequests() {
  const { user, refreshUser } = useAuth()
  const organization = user.organization
  const verified = Boolean(organization?.is_verified)
  const { data, error, loading, reload } = useApiResource(() => listRequests(), 'org-requests')
  const [formOpen, setFormOpen] = useState(false)
  const [cancelTarget, setCancelTarget] = useState(null)
  const [flash, setFlash] = useState('')

  const requests = data ?? []
  const open = requests.filter((r) => !CLOSED.includes(r.status))
  const sum = (list, key) => list.reduce((total, r) => total + r.items.reduce((s, i) => s + i[key], 0), 0)

  const newRequestButton = (
    <Button onClick={() => setFormOpen(true)} disabled={!verified}>
      <Plus className="size-4" aria-hidden="true" />
      New request
    </Button>
  )

  return (
    <>
      <PageHeader
        eyebrow={organization?.name}
        title="Relief requests"
        description="Tell us what your community needs. Approved requests are matched with verified donations."
        actions={newRequestButton}
      />

      <div className="mt-6 space-y-4">
        {!verified && (
          <Alert tone="warning" title="Awaiting verification">
            An administrator needs to verify {organization?.name ?? 'your organization'} before you can submit
            relief requests.{' '}
            <button type="button" onClick={refreshUser} className="font-semibold underline underline-offset-2">
              Check again
            </button>
          </Alert>
        )}
        {flash && (
          <Alert tone="success" onDismiss={() => setFlash('')}>
            {flash}
          </Alert>
        )}
        {error && <Alert tone="error">{getErrorMessage(error)}</Alert>}
      </div>

      <div className="mt-6 grid gap-4 sm:grid-cols-3">
        <StatTile label="Open requests" value={open.length} />
        <StatTile label="Items still needed" value={sum(open, 'quantity_remaining')} />
        <StatTile label="Items delivered" value={sum(requests, 'quantity_fulfilled')} />
      </div>

      <h2 className="mt-10 font-display text-xl font-semibold">Your requests</h2>
      {loading && !data ? (
        <p className="mt-4 text-sm text-charcoal-500">Loading requests…</p>
      ) : requests.length === 0 ? (
        <EmptyState
          className="mt-4"
          icon={ClipboardList}
          title="No requests yet"
          description={
            verified ? 'Post your first request and WinterCare AI will start finding matching donations.' : 'You can post requests once your organization is verified.'
          }
          action={verified ? newRequestButton : undefined}
        />
      ) : (
        <ul className="mt-4 space-y-4">
          {requests.map((request) => (
            <RequestCard key={request.id} request={request} onCancel={setCancelTarget} />
          ))}
        </ul>
      )}

      <Modal
        open={formOpen}
        onClose={() => setFormOpen(false)}
        size="lg"
        title="New relief request"
        description="An administrator reviews each request, with help from AI priority analysis."
      >
        <RequestForm
          defaultCity={organization?.city ?? ''}
          onCancel={() => setFormOpen(false)}
          onCreated={(request) => {
            setFormOpen(false)
            setFlash(`Request #${request.id} submitted for review.`)
            reload()
          }}
        />
      </Modal>

      <ConfirmDialog
        open={Boolean(cancelTarget)}
        onClose={() => setCancelTarget(null)}
        title="Cancel this request?"
        message={cancelTarget ? `“${cancelTarget.title}” will be withdrawn and no longer matched with donations.` : ''}
        confirmLabel="Cancel request"
        onConfirm={async () => {
          await cancelRequest(cancelTarget.id)
          setFlash(`Request #${cancelTarget.id} was cancelled.`)
          reload()
        }}
      />
    </>
  )
}

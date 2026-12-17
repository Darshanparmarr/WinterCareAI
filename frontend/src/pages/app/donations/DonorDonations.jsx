import { Check, ChevronDown, HandHeart, MapPin, Plus, Route } from 'lucide-react'
import { useEffect, useId, useState } from 'react'
import { useLocation, useNavigate } from 'react-router'
import ConfirmDialog from '../../../components/app/ConfirmDialog'
import ItemChips from '../../../components/app/ItemChips'
import DonationJourney from '../../../components/journey/DonationJourney'
import Alert from '../../../components/ui/Alert'
import Button from '../../../components/ui/Button'
import Card from '../../../components/ui/Card'
import EmptyState from '../../../components/ui/EmptyState'
import Modal from '../../../components/ui/Modal'
import PageHeader from '../../../components/ui/PageHeader'
import StatTile from '../../../components/ui/StatTile'
import StatusBadge from '../../../components/ui/StatusBadge'
import { useApiResource } from '../../../hooks/useApiResource'
import { useMeta } from '../../../hooks/useMeta'
import { cancelDonation, listDonations } from '../../../services/donationService'
import { cn } from '../../../utils/cn'
import { getErrorMessage } from '../../../utils/errors'
import { formatDate } from '../../../utils/format'
import { DONATION_FLOW } from '../../../utils/workflow'
import DonationForm from './DonationForm'

const CLOSED = ['REJECTED', 'CANCELLED']

/** Horizontal tracker: Pending -> Approved -> Assigned -> Collected -> Delivered. */
function DonationTracker({ status }) {
  const current = DONATION_FLOW.findIndex((step) => step.status === status)
  return (
    <ol className="mt-5 grid grid-cols-5 gap-1" aria-label="Donation progress">
      {DONATION_FLOW.map((step, index) => {
        const done = index < current
        const active = index === current
        return (
          <li key={step.status} className="flex flex-col items-center text-center">
            <div className="flex w-full items-center">
              <span className={cn('h-0.5 flex-1', index === 0 ? 'invisible' : done || active ? 'bg-amber-400' : 'bg-cream-300')} />
              <span
                className={cn(
                  'grid size-6 shrink-0 place-items-center rounded-full text-[10px] font-semibold',
                  done && 'bg-amber-400 text-charcoal-900',
                  active && 'bg-orange-700 text-white ring-4 ring-orange-100',
                  !done && !active && 'bg-cream-200 text-charcoal-400',
                )}
                aria-current={active ? 'step' : undefined}
              >
                {done ? <Check className="size-3.5" aria-hidden="true" /> : index + 1}
              </span>
              <span
                className={cn('h-0.5 flex-1', index === DONATION_FLOW.length - 1 ? 'invisible' : done ? 'bg-amber-400' : 'bg-cream-300')}
              />
            </div>
            <span className={cn('mt-1.5 text-[11px] leading-tight', active ? 'font-semibold text-charcoal-900' : 'text-charcoal-500')}>
              {step.label}
            </span>
          </li>
        )
      })}
    </ol>
  )
}

function DonationCard({ donation, onCancel }) {
  const { labels } = useMeta()
  const [journeyOpen, setJourneyOpen] = useState(false)
  const journeyId = useId()
  const canCancel =
    ['PENDING', 'APPROVED'].includes(donation.status) && donation.items.every((item) => item.quantity_allocated === 0)

  return (
    <Card as="li" className="p-5 sm:p-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="flex flex-wrap items-center gap-x-2 text-xs text-charcoal-500">
            <span className="font-semibold text-charcoal-700">Donation #{donation.id}</span>
            <span>{formatDate(donation.created_at)}</span>
            <span className="inline-flex items-center gap-1">
              <MapPin className="size-3" aria-hidden="true" />
              {donation.pickup_city}
            </span>
          </p>
          <p className="mt-1.5 text-charcoal-900">{donation.description}</p>
        </div>
        <StatusBadge status={donation.status} />
      </div>

      <div className="mt-4">
        <ItemChips items={donation.items} />
      </div>

      {donation.allocations.length > 0 && (
        <div className="mt-4 rounded-xl bg-emerald-50/70 px-4 py-3">
          <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1">
            <p className="text-xs font-semibold tracking-wide text-emerald-900 uppercase">Where your donation is going</p>
            <button
              type="button"
              onClick={() => setJourneyOpen((open) => !open)}
              aria-expanded={journeyOpen}
              aria-controls={journeyId}
              className="inline-flex items-center gap-1.5 rounded-lg px-2 py-1 text-sm font-medium text-emerald-900 hover:bg-emerald-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-orange-700"
            >
              <Route className="size-4" aria-hidden="true" />
              {journeyOpen ? 'Hide the journey' : 'Follow its journey'}
              <ChevronDown className={cn('size-4 transition-transform', journeyOpen && 'rotate-180')} aria-hidden="true" />
            </button>
          </div>
          {journeyOpen ? (
            <DonationJourney id={journeyId} donationId={donation.id} version={donation.updated_at} />
          ) : (
            <ul className="mt-2 space-y-1.5">
              {donation.allocations.map((allocation) => (
                <li key={allocation.id} className="flex flex-wrap items-center gap-x-2 gap-y-1 text-sm text-charcoal-800">
                  <HandHeart className="size-4 text-emerald-700" aria-hidden="true" />
                  <span>
                    {allocation.quantity} {(labels.category[allocation.category] ?? allocation.category).toLowerCase()} to{' '}
                    <span className="font-medium">{allocation.organization_name}</span>, {allocation.city}
                  </span>
                  <StatusBadge status={allocation.status} />
                  {allocation.delivered_at && (
                    <span className="text-xs text-charcoal-500">{formatDate(allocation.delivered_at)}</span>
                  )}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      {donation.status === 'REJECTED' && (
        <div className="mt-4 rounded-xl bg-red-50 px-4 py-3 text-sm text-red-800">
          <span className="font-semibold">Not accepted: </span>
          {donation.rejection_reason}
        </div>
      )}
      {!CLOSED.includes(donation.status) && <DonationTracker status={donation.status} />}

      {canCancel && (
        <div className="mt-4 flex justify-end border-t border-cream-200 pt-3">
          <Button variant="ghost" size="sm" onClick={() => onCancel(donation)}>
            Cancel donation
          </Button>
        </div>
      )}
    </Card>
  )
}

export default function DonorDonations() {
  const { data: donations, error, loading, reload } = useApiResource(() => listDonations(), 'donor-donations')
  const location = useLocation()
  const navigate = useNavigate()
  // "Donate for Srinagar" on a warmth appeal opens the form with what that city is missing.
  const [appeal, setAppeal] = useState(() => location.state?.appeal ?? null)
  const [formOpen, setFormOpen] = useState(() => Boolean(location.state?.appeal))
  const [cancelTarget, setCancelTarget] = useState(null)
  const [flash, setFlash] = useState('')

  // Forget the appeal in the browser history, so Back or a reload does not open the form again.
  useEffect(() => {
    if (location.state?.appeal) navigate(location.pathname, { replace: true, state: null })
  }, [location, navigate])

  function closeForm() {
    setFormOpen(false)
    setAppeal(null)
  }

  const list = donations ?? []
  const active = list.filter((d) => !CLOSED.includes(d.status))
  const stats = {
    total: list.length,
    items: active.reduce((sum, d) => sum + d.total_quantity, 0),
    pending: list.filter((d) => d.status === 'PENDING').length,
  }

  const newDonationButton = (
    <Button onClick={() => setFormOpen(true)}>
      <Plus className="size-4" aria-hidden="true" />
      New donation
    </Button>
  )

  return (
    <>
      <PageHeader
        title="My donations"
        description="Every donation is reviewed by an administrator, then matched to the relief request that needs it most."
        actions={newDonationButton}
      />

      {flash && (
        <Alert tone="success" className="mt-6" onDismiss={() => setFlash('')}>
          {flash}
        </Alert>
      )}
      {error && (
        <Alert tone="error" className="mt-6">
          {getErrorMessage(error)}
        </Alert>
      )}

      <div className="mt-6 grid gap-4 sm:grid-cols-3">
        <StatTile label="Donations" value={stats.total} />
        <StatTile label="Items pledged" value={stats.items} hint="Excludes rejected and cancelled" />
        <StatTile label="Awaiting review" value={stats.pending} />
      </div>

      <h2 className="mt-10 font-display text-xl font-semibold">History</h2>
      {loading && !donations ? (
        <p className="mt-4 text-sm text-charcoal-500">Loading your donations…</p>
      ) : list.length === 0 ? (
        <EmptyState
          className="mt-4"
          icon={HandHeart}
          title="No donations yet"
          description="Your first donation could keep a family warm this winter."
          action={newDonationButton}
        />
      ) : (
        <ul className="mt-4 space-y-4">
          {list.map((donation) => (
            <DonationCard key={donation.id} donation={donation} onCancel={setCancelTarget} />
          ))}
        </ul>
      )}

      <Modal
        open={formOpen}
        onClose={closeForm}
        size="lg"
        title={appeal ? `Donate for ${appeal.city}` : 'New donation'}
        description="An administrator reviews every donation before it is matched to a request."
      >
        <DonationForm
          key={appeal?.city ?? 'new'}
          appeal={appeal}
          onCancel={closeForm}
          onCreated={(donation) => {
            const thanks = appeal ? ` Thank you for answering the ${appeal.city} appeal.` : ''
            closeForm()
            setFlash(`Donation #${donation.id} submitted.${thanks} We'll let you know once it has been reviewed.`)
            reload()
          }}
        />
      </Modal>

      <ConfirmDialog
        open={Boolean(cancelTarget)}
        onClose={() => setCancelTarget(null)}
        title="Cancel this donation?"
        message={cancelTarget ? `Donation #${cancelTarget.id} will be withdrawn and removed from inventory.` : ''}
        confirmLabel="Cancel donation"
        onConfirm={async () => {
          await cancelDonation(cancelTarget.id)
          setFlash(`Donation #${cancelTarget.id} was cancelled.`)
          reload()
        }}
      />
    </>
  )
}

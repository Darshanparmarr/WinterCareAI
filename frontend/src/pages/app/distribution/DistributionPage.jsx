import { ArrowRight, Hourglass, Route, Truck, UserPlus } from 'lucide-react'
import { useState } from 'react'
import ConfirmDialog from '../../../components/app/ConfirmDialog'
import { DeadlineCell } from '../../../components/distribution/DeliveryDeadline'
import Alert from '../../../components/ui/Alert'
import Button from '../../../components/ui/Button'
import EmptyState from '../../../components/ui/EmptyState'
import FilterTabs from '../../../components/ui/FilterTabs'
import Modal from '../../../components/ui/Modal'
import PageHeader from '../../../components/ui/PageHeader'
import SelectField from '../../../components/ui/SelectField'
import StatTile from '../../../components/ui/StatTile'
import StatusBadge from '../../../components/ui/StatusBadge'
import { Table, Td, Th } from '../../../components/ui/Table'
import { useApiResource } from '../../../hooks/useApiResource'
import { assignVolunteer, cancelDistribution, listDistributions, listVolunteers } from '../../../services/distributionService'
import { racingTheCold } from '../../../utils/deadlines'
import { getErrorMessage } from '../../../utils/errors'
import { formatDate, formatDateTime, formatKm } from '../../../utils/format'

const ACTIVE = ['ASSIGNED', 'ACCEPTED', 'PICKED_UP']

const needsVolunteer = (d) => d.status === 'ALLOCATED' && !(d.assignment && ACTIVE.includes(d.assignment.status))

const FILTERS = [
  { value: 'NEEDS_VOLUNTEER', label: 'Needs a volunteer', test: needsVolunteer, empty: 'Every allocation awaiting pickup has a volunteer.' },
  { value: 'ALLOCATED', label: 'Awaiting pickup', test: (d) => d.status === 'ALLOCATED', empty: 'Nothing is waiting for pickup.' },
  { value: 'IN_TRANSIT', label: 'In transit', test: (d) => d.status === 'IN_TRANSIT', empty: 'Nothing is on the road right now.' },
  { value: 'DELIVERED', label: 'Delivered', test: (d) => d.status === 'DELIVERED', empty: 'No deliveries recorded yet.' },
  { value: 'ALL', label: 'All', test: () => true, empty: 'No allocations yet. Approve AI recommendations on the AI matching page.' },
]

function AssignDialog({ target, onClose, onAssigned }) {
  const { data: volunteers, error: loadError } = useApiResource(listVolunteers, target ? `volunteers-${target.id}` : 'volunteers')
  const [volunteerId, setVolunteerId] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const close = () => {
    setVolunteerId('')
    setError('')
    onClose()
  }

  async function submit(event) {
    event.preventDefault()
    if (!volunteerId) {
      setError('Choose a volunteer.')
      return
    }
    setBusy(true)
    try {
      const updated = await assignVolunteer(target.id, volunteerId)
      onAssigned(updated)
      close()
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  const options = (volunteers ?? []).map((v) => ({
    value: String(v.id),
    label: `${v.full_name} · ${v.active_tasks} active, ${v.completed_tasks} delivered`,
  }))

  return (
    <Modal
      open={Boolean(target)}
      onClose={close}
      title={target ? `Assign a volunteer to allocation #${target.id}` : ''}
      description={
        target
          ? `Pick up ${target.quantity} ${target.label.toLowerCase()} in ${target.donation.pickup_city} and deliver to ${target.request.organization.name} (${formatKm(target.distance_km)}).`
          : ''
      }
    >
      <form onSubmit={submit} noValidate className="space-y-5">
        {(error || loadError) && <Alert tone="error">{error || getErrorMessage(loadError)}</Alert>}
        <SelectField
          label="Volunteer"
          placeholder={volunteers ? 'Select a volunteer' : 'Loading…'}
          options={options}
          value={volunteerId}
          onChange={(event) => {
            setVolunteerId(event.target.value)
            setError('')
          }}
        />
        <div className="flex justify-end gap-2">
          <Button variant="ghost" onClick={close}>
            Cancel
          </Button>
          <Button type="submit" disabled={busy}>
            {busy ? 'Assigning…' : 'Assign volunteer'}
          </Button>
        </div>
      </form>
    </Modal>
  )
}

/** /app/distribution - every approved allocation from pickup to delivery (admin). */
export default function DistributionPage() {
  const { data, error, loading, reload } = useApiResource(() => listDistributions(), 'distributions')
  const [filter, setFilter] = useState('NEEDS_VOLUNTEER')
  const [feedback, setFeedback] = useState(null)
  const [assignTarget, setAssignTarget] = useState(null)
  const [cancelTarget, setCancelTarget] = useState(null)

  const records = data ?? []
  const current = FILTERS.find((f) => f.value === filter)
  const visible = records.filter(current.test)
  const tabs = FILTERS.map((f) => ({ value: f.value, label: f.label, count: records.filter(f.test).length }))
  const delivered = records.filter((d) => d.status === 'DELIVERED')
  const racing = racingTheCold(records.map((d) => d.deadline))

  return (
    <>
      <PageHeader
        title="Distribution"
        description="Every approved allocation from pickup to delivery, soonest cold first: each one should arrive before the cold wave reaches its city. Assign a volunteer to each; their updates from the field appear here."
      />

      <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatTile label="Needs a volunteer" value={records.filter(needsVolunteer).length} icon={UserPlus} tone={records.some(needsVolunteer) ? 'warning' : 'default'} />
        <StatTile
          label="Racing the cold"
          value={racing.total}
          icon={Hourglass}
          tone={racing.total ? 'warning' : 'default'}
          hint={racing.total ? `${racing.late} may arrive after the cold · ${racing.tight} tight` : 'Everything on its way is ahead of the cold'}
        />
        <StatTile label="In transit" value={records.filter((d) => d.status === 'IN_TRANSIT').length} icon={Truck} />
        <StatTile
          label="Items delivered"
          value={delivered.reduce((sum, d) => sum + d.quantity, 0)}
          icon={Route}
          hint={`${delivered.length} completed deliveries`}
        />
      </div>

      <div className="mt-6 space-y-4">
        {feedback && (
          <Alert tone={feedback.tone} onDismiss={() => setFeedback(null)}>
            {feedback.text}
          </Alert>
        )}
        {error && <Alert tone="error">{getErrorMessage(error)}</Alert>}
        {racing.late > 0 && (
          <Alert tone="warning" title={`${racing.late === 1 ? '1 delivery' : `${racing.late} deliveries`} may arrive after the cold`}>
            Assign a volunteer and send it now, or cancel it and approve a closer donation. Each one says why under Before the cold.
          </Alert>
        )}
        <FilterTabs tabs={tabs} value={filter} onChange={setFilter} label="Filter allocations" />
      </div>

      {loading && !data ? (
        <p className="mt-6 text-sm text-charcoal-500">Loading allocations…</p>
      ) : visible.length === 0 ? (
        <EmptyState className="mt-6" icon={Route} title="Nothing here" description={current.empty} />
      ) : (
        <Table caption="Allocations" className="mt-6">
          <thead>
            <tr>
              <Th>Allocation</Th>
              <Th>Pickup</Th>
              <Th aria-label="to" />
              <Th>Deliver to</Th>
              <Th>Before the cold</Th>
              <Th>Volunteer</Th>
              <Th>Status</Th>
              <Th className="text-right">Actions</Th>
            </tr>
          </thead>
          <tbody>
            {visible.map((d) => {
              const assignment = d.assignment
              return (
                <tr key={d.id}>
                  <Td className="whitespace-nowrap">
                    <p className="font-semibold text-charcoal-900">
                      {d.quantity} × {d.label}
                    </p>
                    <p className="mt-0.5 text-xs text-charcoal-500">
                      #{d.id} · approved {formatDate(d.created_at)}
                    </p>
                  </Td>
                  <Td>
                    <p className="text-charcoal-900">{d.donation.donor?.full_name}</p>
                    <p className="mt-0.5 text-xs text-charcoal-500">
                      Donation #{d.donation.id} · {d.donation.pickup_city}
                    </p>
                  </Td>
                  <Td className="px-0 text-center text-xs whitespace-nowrap text-charcoal-400">
                    <ArrowRight className="mx-auto size-4" aria-hidden="true" />
                    {formatKm(d.distance_km)}
                  </Td>
                  <Td>
                    <p className="text-charcoal-900">{d.request.organization.name}</p>
                    <p className="mt-0.5 text-xs text-charcoal-500">
                      Request #{d.request.id} · {d.request.city}
                    </p>
                  </Td>
                  <Td>
                    <DeadlineCell deadline={d.deadline} />
                  </Td>
                  <Td>
                    {assignment ? (
                      <>
                        <p className="text-charcoal-900">{assignment.volunteer.full_name}</p>
                        <p className="mt-0.5 text-xs text-charcoal-500">
                          <StatusBadge status={assignment.status} />
                        </p>
                        {assignment.status === 'DECLINED' && assignment.notes && (
                          <p className="mt-1 max-w-48 text-xs text-charcoal-500">“{assignment.notes}”</p>
                        )}
                      </>
                    ) : (
                      <span className="text-xs text-charcoal-400">Not assigned</span>
                    )}
                  </Td>
                  <Td>
                    <StatusBadge status={d.status} />
                    {d.delivered_at && <p className="mt-1 text-xs text-charcoal-500">{formatDateTime(d.delivered_at)}</p>}
                  </Td>
                  <Td className="text-right whitespace-nowrap">
                    {d.status === 'ALLOCATED' ? (
                      <div className="inline-flex gap-2">
                        {needsVolunteer(d) && (
                          <Button size="sm" onClick={() => setAssignTarget(d)}>
                            Assign
                          </Button>
                        )}
                        <Button size="sm" variant="secondary" onClick={() => setCancelTarget(d)}>
                          Cancel
                        </Button>
                      </div>
                    ) : (
                      <span className="text-xs text-charcoal-400">No action needed</span>
                    )}
                  </Td>
                </tr>
              )
            })}
          </tbody>
        </Table>
      )}

      <AssignDialog
        target={assignTarget}
        onClose={() => setAssignTarget(null)}
        onAssigned={(updated) => {
          setFeedback({
            tone: 'success',
            text: `${updated.assignment.volunteer.full_name} is assigned to allocation #${updated.id}. They will see it under My tasks.`,
          })
          reload()
        }}
      />
      <ConfirmDialog
        open={Boolean(cancelTarget)}
        onClose={() => setCancelTarget(null)}
        title={cancelTarget ? `Cancel allocation #${cancelTarget.id}?` : ''}
        message={
          cancelTarget
            ? `The ${cancelTarget.quantity} ${cancelTarget.label.toLowerCase()} go back into inventory and request #${cancelTarget.request.id} needs them again. Any assigned volunteer is released.`
            : ''
        }
        confirmLabel="Cancel allocation"
        onConfirm={async () => {
          await cancelDistribution(cancelTarget.id)
          setFeedback({ tone: 'success', text: `Allocation #${cancelTarget.id} was cancelled and its stock released.` })
          reload()
        }}
      />
    </>
  )
}

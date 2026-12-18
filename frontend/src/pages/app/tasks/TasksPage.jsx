import { ArrowDown, Check, History, Mail, MapPin, PackageCheck, Truck } from 'lucide-react'
import { useState } from 'react'
import ConfirmDialog from '../../../components/app/ConfirmDialog'
import ReasonDialog from '../../../components/app/ReasonDialog'
import { DeadlineNote } from '../../../components/distribution/DeliveryDeadline'
import Alert from '../../../components/ui/Alert'
import Button from '../../../components/ui/Button'
import Card from '../../../components/ui/Card'
import EmptyState from '../../../components/ui/EmptyState'
import PageHeader from '../../../components/ui/PageHeader'
import StatTile from '../../../components/ui/StatTile'
import StatusBadge, { UrgencyBadge } from '../../../components/ui/StatusBadge'
import { useApiResource } from '../../../hooks/useApiResource'
import { useMeta } from '../../../hooks/useMeta'
import { acceptTask, declineTask, deliverTask, listTasks, pickupTask } from '../../../services/distributionService'
import { cn } from '../../../utils/cn'
import { getErrorMessage } from '../../../utils/errors'
import { formatDateTime, formatKm } from '../../../utils/format'

const STEPS = [
  { status: 'ASSIGNED', label: 'Assigned', at: 'created_at' },
  { status: 'ACCEPTED', label: 'Accepted', at: 'accepted_at' },
  { status: 'PICKED_UP', label: 'Picked up', at: 'picked_up_at' },
  { status: 'DELIVERED', label: 'Delivered', at: 'delivered_at' },
]
const ACTIVE = ['ASSIGNED', 'ACCEPTED', 'PICKED_UP']

function TaskSteps({ task }) {
  const current = STEPS.findIndex((s) => s.status === task.status)
  return (
    <ol className="grid grid-cols-4 gap-1" aria-label="Task progress">
      {STEPS.map((step, index) => {
        const done = index <= current
        return (
          <li key={step.status} className="text-center">
            <span
              className={cn(
                'mx-auto grid size-6 place-items-center rounded-full text-[10px] font-semibold',
                done ? 'bg-amber-400 text-charcoal-900' : 'bg-cream-200 text-charcoal-400',
                index === current && 'ring-4 ring-amber-100',
              )}
              aria-current={index === current ? 'step' : undefined}
            >
              {done ? <Check className="size-3.5" aria-hidden="true" /> : index + 1}
            </span>
            <span className={cn('mt-1 block text-[11px] leading-tight', done ? 'font-medium text-charcoal-900' : 'text-charcoal-500')}>
              {step.label}
            </span>
            {task[step.at] && <span className="block text-[10px] text-charcoal-400">{formatDateTime(task[step.at])}</span>}
          </li>
        )
      })}
    </ol>
  )
}

function Stop({ icon: Icon, title, place, person }) {
  return (
    <div className="flex gap-3">
      <span className="grid size-9 shrink-0 place-items-center rounded-xl bg-cream-200 text-charcoal-700">
        <Icon className="size-4" aria-hidden="true" />
      </span>
      <div className="min-w-0 text-sm">
        <p className="text-xs font-semibold tracking-wide text-charcoal-500 uppercase">{title}</p>
        <p className="font-medium text-charcoal-900">{place}</p>
        {person && (
          <p className="mt-0.5 flex flex-wrap items-center gap-x-2 text-xs text-charcoal-500">
            {person.full_name}
            <a href={`mailto:${person.email}`} className="inline-flex items-center gap-1 text-orange-700 hover:text-orange-800">
              <Mail className="size-3" aria-hidden="true" />
              {person.email}
            </a>
          </p>
        )}
      </div>
    </div>
  )
}

function TaskCard({ task, busy, onAction, onDecline, onDeliver }) {
  const { labels } = useMeta()
  const d = task.distribution
  return (
    <Card as="li" className="p-5 sm:p-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-xs text-charcoal-500">
            Task #{task.id} · assigned by {task.assigned_by.full_name} · {formatDateTime(task.created_at)}
          </p>
          <h3 className="mt-1 font-display text-lg font-semibold text-charcoal-900">
            {d.quantity} × {d.label} <span className="font-sans text-sm font-normal text-charcoal-500">({labels.condition[d.condition] ?? d.condition})</span>
          </h3>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <UrgencyBadge urgency={d.request.urgency} />
          <StatusBadge status={task.status} />
        </div>
      </div>

      <div className="mt-5 space-y-2">
        <Stop icon={MapPin} title="Pick up" place={`Donation #${d.donation.id}, ${d.donation.pickup_city}`} person={d.donation.donor} />
        <p className="flex items-center gap-2 pl-2.5 text-xs text-charcoal-400">
          <ArrowDown className="size-4" aria-hidden="true" />
          {formatKm(d.distance_km)}
        </p>
        <Stop icon={PackageCheck} title="Deliver to" place={`${d.request.organization.name}, ${d.request.city}`} person={d.request.contact} />
      </div>

      {ACTIVE.includes(task.status) && d.deadline && <DeadlineNote deadline={d.deadline} className="mt-5" />}

      <div className="mt-5 border-t border-cream-200 pt-4">
        <TaskSteps task={task} />
      </div>

      {task.status === 'DECLINED' && task.notes && (
        <p className="mt-4 rounded-xl bg-cream-100 px-4 py-2.5 text-sm text-charcoal-700">
          You declined: “{task.notes}”
        </p>
      )}

      {ACTIVE.includes(task.status) && (
        <div className="mt-5 flex flex-wrap justify-end gap-2 border-t border-cream-200 pt-4">
          {task.status !== 'PICKED_UP' && (
            <Button variant="ghost" size="sm" disabled={busy} onClick={() => onDecline(task)}>
              Decline
            </Button>
          )}
          {task.status === 'ASSIGNED' && (
            <Button size="sm" disabled={busy} onClick={() => onAction(task, acceptTask, `Task #${task.id} accepted. Contact the donor to arrange pickup.`)}>
              Accept task
            </Button>
          )}
          {task.status === 'ACCEPTED' && (
            <Button size="sm" disabled={busy} onClick={() => onAction(task, pickupTask, `Marked as picked up. Safe travels to ${d.request.organization.name}.`)}>
              <Truck className="size-4" aria-hidden="true" />
              Mark picked up
            </Button>
          )}
          {task.status === 'PICKED_UP' && (
            <Button size="sm" disabled={busy} onClick={() => onDeliver(task)}>
              <PackageCheck className="size-4" aria-hidden="true" />
              Mark delivered
            </Button>
          )}
        </div>
      )}
    </Card>
  )
}

/** /app/tasks - a volunteer's pickup-and-delivery assignments and activity history. */
export default function TasksPage() {
  const { data, error, loading, reload } = useApiResource(listTasks, 'volunteer-tasks')
  const [busyId, setBusyId] = useState(null)
  const [feedback, setFeedback] = useState(null)
  const [declineTarget, setDeclineTarget] = useState(null)
  const [deliverTarget, setDeliverTarget] = useState(null)

  const tasks = data ?? []
  const active = tasks.filter((t) => ACTIVE.includes(t.status))
  const history = tasks.filter((t) => !ACTIVE.includes(t.status))
  const delivered = tasks.filter((t) => t.status === 'DELIVERED')

  async function act(task, action, message) {
    setBusyId(task.id)
    setFeedback(null)
    try {
      await action(task.id)
      setFeedback({ tone: 'success', text: message })
      reload()
    } catch (err) {
      setFeedback({ tone: 'error', text: getErrorMessage(err) })
    } finally {
      setBusyId(null)
    }
  }

  const card = (task) => (
    <TaskCard
      key={task.id}
      task={task}
      busy={busyId === task.id}
      onAction={act}
      onDecline={setDeclineTarget}
      onDeliver={setDeliverTarget}
    />
  )

  return (
    <>
      <PageHeader
        title="My tasks"
        description="Pickups and deliveries assigned to you, soonest cold first: each should arrive before the cold wave reaches its city. Update each step from the field so donors and organizations can follow along."
      />

      <div className="mt-6 grid gap-4 sm:grid-cols-3">
        <StatTile label="Active tasks" value={active.length} icon={Truck} />
        <StatTile label="Deliveries completed" value={delivered.length} icon={PackageCheck} />
        <StatTile label="Items delivered" value={delivered.reduce((sum, t) => sum + t.distribution.quantity, 0)} icon={History} />
      </div>

      <div className="mt-6 space-y-4">
        {feedback && (
          <Alert tone={feedback.tone} onDismiss={() => setFeedback(null)}>
            {feedback.text}
          </Alert>
        )}
        {error && <Alert tone="error">{getErrorMessage(error)}</Alert>}
      </div>

      <section aria-labelledby="active-heading" className="mt-6">
        <h2 id="active-heading" className="font-display text-xl font-semibold text-charcoal-900">
          Active
        </h2>
        {loading && !data ? (
          <p className="mt-4 text-sm text-charcoal-500">Loading tasks…</p>
        ) : active.length === 0 ? (
          <EmptyState className="mt-4" icon={Truck} title="No active tasks" description="When an administrator assigns you a pickup, it appears here." />
        ) : (
          <ul className="mt-4 space-y-4">{active.map(card)}</ul>
        )}
      </section>

      {history.length > 0 && (
        <section aria-labelledby="history-heading" className="mt-10">
          <h2 id="history-heading" className="font-display text-xl font-semibold text-charcoal-900">
            Activity history
          </h2>
          <ul className="mt-4 space-y-4">{history.map(card)}</ul>
        </section>
      )}

      <ReasonDialog
        open={Boolean(declineTarget)}
        onClose={() => setDeclineTarget(null)}
        title={declineTarget ? `Decline task #${declineTarget.id}?` : ''}
        description="An administrator will assign someone else. Your reason helps them plan."
        confirmLabel="Decline task"
        onSubmit={async (reason) => {
          await declineTask(declineTarget.id, reason)
          setFeedback({ tone: 'success', text: `Task #${declineTarget.id} was handed back.` })
          reload()
        }}
      />
      <ConfirmDialog
        open={Boolean(deliverTarget)}
        onClose={() => setDeliverTarget(null)}
        title="Confirm delivery"
        message={
          deliverTarget
            ? `Confirm that ${deliverTarget.distribution.quantity} ${deliverTarget.distribution.label.toLowerCase()} were handed over to ${deliverTarget.distribution.request.organization.name}. This updates their request and the inventory.`
            : ''
        }
        confirmLabel="Yes, delivered"
        cancelLabel="Not yet"
        onConfirm={async () => {
          await deliverTask(deliverTarget.id)
          setFeedback({ tone: 'success', text: `Delivery recorded. Thank you for keeping someone warm tonight.` })
          reload()
        }}
      />
    </>
  )
}

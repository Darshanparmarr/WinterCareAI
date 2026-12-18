import { cn } from '../../utils/cn'
import { formatNight } from '../../utils/coldwave'
import { DEADLINE_STATES } from '../../utils/deadlines'
import Badge from '../ui/Badge'

/** "Ahead of the cold", "Tight", "At risk"… with its icon. */
export function DeadlineBadge({ deadline, className }) {
  const meta = DEADLINE_STATES[deadline.state]
  const Icon = meta.icon
  return (
    <Badge tone={meta.tone} className={cn('whitespace-nowrap', className)}>
      <Icon className="size-3.5" aria-hidden="true" />
      {meta.label}
    </Badge>
  )
}

function coldLine(deadline) {
  if (!deadline.cold_from) return null
  const demo = deadline.source === 'demo' ? ' (demo forecast)' : ''
  // "Sun 20 Dec", as in the headline above it
  return `${deadline.label} from ${formatNight(deadline.cold_from).replace(',', '')}${demo}`
}

/** The Distribution table's "Before the cold" cell; a dash once delivered or cancelled. */
export function DeadlineCell({ deadline }) {
  if (!deadline) return <span className="text-xs text-charcoal-400">-</span>
  const cold = coldLine(deadline)
  return (
    <div className="min-w-44" title={deadline.summary}>
      <DeadlineBadge deadline={deadline} />
      <p className="mt-1 text-xs font-medium text-charcoal-900">{deadline.headline}</p>
      {cold && <p className="mt-0.5 text-xs text-charcoal-500">{cold}</p>}
    </div>
  )
}

/** On a volunteer's task card: when to leave, and why. */
export function DeadlineNote({ deadline, className }) {
  const meta = DEADLINE_STATES[deadline.state]
  const Icon = meta.icon
  return (
    <div className={cn('flex gap-3 rounded-xl px-4 py-3 text-sm ring-1 ring-inset', meta.box, className)}>
      <Icon className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
      <div>
        <p className="font-semibold">{meta.title}</p>
        <p className="mt-0.5">{deadline.summary}</p>
        {deadline.source === 'demo' && <p className="mt-1 text-xs opacity-75">Demo forecast, not a real one.</p>}
      </div>
    </div>
  )
}

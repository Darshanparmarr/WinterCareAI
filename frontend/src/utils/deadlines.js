import { CircleCheck, CloudOff, Hourglass, Sun, TriangleExclamationPoint } from 'lucide-react'

/**
 * Deliver before the cold: how each deadline state is shown (backend: services/deadlines.py).
 * Colour never stands alone: every state has an icon and a label.
 */
export const DEADLINE_STATES = {
  late: {
    label: 'At risk',
    title: 'At risk: may arrive after the cold',
    tone: 'red',
    icon: TriangleExclamationPoint,
    box: 'bg-red-50 text-red-800 ring-red-200',
  },
  tight: {
    label: 'Tight',
    title: 'Tight: less than 12 hours to spare',
    tone: 'orange',
    icon: Hourglass,
    box: 'bg-orange-50 text-orange-900 ring-orange-200',
  },
  on_time: {
    label: 'Ahead of the cold',
    title: 'Ahead of the cold',
    tone: 'green',
    icon: CircleCheck,
    box: 'bg-emerald-50 text-emerald-800 ring-emerald-200',
  },
  clear: {
    label: 'No cold wave',
    title: 'No cold wave forecast',
    tone: 'neutral',
    icon: Sun,
    box: 'bg-cream-100 text-charcoal-700 ring-cream-300',
  },
  no_forecast: {
    label: 'No forecast',
    title: 'No forecast in use',
    tone: 'neutral',
    icon: CloudOff,
    box: 'bg-cream-100 text-charcoal-700 ring-cream-300',
  },
}

/** Allocations on their way whose deadline is late or tight, counted per state. */
export function racingTheCold(deadlines) {
  const counts = { late: 0, tight: 0 }
  for (const deadline of deadlines) {
    if (deadline && deadline.state in counts) counts[deadline.state] += 1
  }
  return { ...counts, total: counts.late + counts.tight }
}

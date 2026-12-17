import { statusLabel } from '../../utils/format'
import Badge from './Badge'

// One tone per lifecycle status (donation, request, allocation and task statuses share this map).
const TONE = {
  PENDING: 'amber',
  SUBMITTED: 'amber',
  UNDER_REVIEW: 'frost',
  APPROVED: 'green',
  ASSIGNED: 'frost',
  COLLECTED: 'frost',
  PARTIALLY_FULFILLED: 'frost',
  DELIVERED: 'green',
  FULFILLED: 'green',
  REJECTED: 'red',
  CANCELLED: 'neutral',
  ALLOCATED: 'amber',
  IN_TRANSIT: 'frost',
  ACCEPTED: 'frost',
  PICKED_UP: 'frost',
  DECLINED: 'neutral',
}

// Clearer wording where the raw status would be ambiguous.
const LABELS = { ALLOCATED: 'Awaiting pickup' }

const URGENCY_TONE = { low: 'neutral', medium: 'amber', high: 'orange', critical: 'red' }

export default function StatusBadge({ status }) {
  return <Badge tone={TONE[status] ?? 'neutral'}>{LABELS[status] ?? statusLabel(status)}</Badge>
}

export function UrgencyBadge({ urgency }) {
  return <Badge tone={URGENCY_TONE[urgency] ?? 'neutral'}>{statusLabel(urgency)} urgency</Badge>
}

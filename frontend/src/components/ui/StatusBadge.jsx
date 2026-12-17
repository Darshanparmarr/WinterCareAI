import { statusLabel } from '../../utils/format'
import Badge from './Badge'

// One tone per lifecycle status (donation and request statuses share this map).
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
}

const URGENCY_TONE = { low: 'neutral', medium: 'amber', high: 'orange', critical: 'red' }

export default function StatusBadge({ status }) {
  return <Badge tone={TONE[status] ?? 'neutral'}>{statusLabel(status)}</Badge>
}

export function UrgencyBadge({ urgency }) {
  return <Badge tone={URGENCY_TONE[urgency] ?? 'neutral'}>{statusLabel(urgency)} urgency</Badge>
}

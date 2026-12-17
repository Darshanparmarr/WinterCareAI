import { Gauge } from 'lucide-react'
import { cn } from '../../utils/cn'

const LEVEL_STYLES = {
  critical: 'bg-red-50 text-red-800 ring-red-200',
  high: 'bg-orange-100 text-orange-900 ring-orange-200',
  medium: 'bg-amber-100 text-amber-900 ring-amber-200',
  low: 'bg-cream-200 text-charcoal-700 ring-cream-300',
}

/** "AI 81 · Critical" pill for a request's AI priority analysis. */
export default function PriorityBadge({ score, level, className }) {
  if (score == null || !level) return null
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium whitespace-nowrap ring-1 ring-inset',
        LEVEL_STYLES[level] ?? LEVEL_STYLES.low,
        className,
      )}
      title="AI priority score (0-100)"
    >
      <Gauge className="size-3.5" aria-hidden="true" />
      <span>
        AI <span className="font-semibold tabular-nums">{Math.round(score)}</span> · {level.charAt(0).toUpperCase() + level.slice(1)}
      </span>
    </span>
  )
}

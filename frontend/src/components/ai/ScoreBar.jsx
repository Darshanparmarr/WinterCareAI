import { cn } from '../../utils/cn'

/** Horizontal 0-100 score meter with the number beside it. */
export default function ScoreBar({ score, label = 'Match score', className }) {
  const value = Math.round(score)
  return (
    <div className={cn('flex items-center gap-2', className)} role="meter" aria-label={label} aria-valuemin={0} aria-valuemax={100} aria-valuenow={value}>
      <div className="h-1.5 w-20 overflow-hidden rounded-full bg-cream-200" aria-hidden="true">
        <div className="h-full rounded-full bg-linear-to-r from-amber-400 to-orange-600" style={{ width: `${value}%` }} />
      </div>
      <span className="w-7 text-right text-sm font-semibold tabular-nums text-charcoal-900">{value}</span>
    </div>
  )
}

import { cn } from '../../utils/cn'

/**
 * Explainable-AI breakdown: one row per factor with its points out of the maximum and the
 * plain-language reason. `factors` = [{ key, label, points, max_points, detail }].
 * `compact` shows bars only, two per row from small screens up (details go in a tooltip).
 */
export default function FactorBars({ factors, compact = false, className }) {
  return (
    <ul className={cn(compact ? 'grid gap-x-6 gap-y-2 sm:grid-cols-2' : 'space-y-3', className)}>
      {factors.map((factor) => {
        const share = factor.max_points ? (factor.points / factor.max_points) * 100 : 0
        return (
          <li key={factor.key} title={compact ? factor.detail : undefined}>
            <div className="flex items-baseline justify-between gap-3 text-xs">
              <span className="font-medium text-charcoal-800">{factor.label}</span>
              <span className="tabular-nums text-charcoal-500">
                <span className="font-semibold text-charcoal-900">{formatPoints(factor.points)}</span> / {factor.max_points}
              </span>
            </div>
            <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-cream-200" aria-hidden="true">
              <div className="h-full rounded-full bg-amber-500" style={{ width: `${share}%` }} />
            </div>
            {!compact && <p className="mt-1 text-xs leading-relaxed text-charcoal-500">{factor.detail}</p>}
          </li>
        )
      })}
    </ul>
  )
}

function formatPoints(points) {
  return Number.isInteger(points) ? points : points.toFixed(1)
}

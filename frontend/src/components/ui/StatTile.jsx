import { cn } from '../../utils/cn'

/** A single headline number with a label. */
export default function StatTile({ label, value, hint, icon: Icon, tone = 'default' }) {
  return (
    <div className="rounded-2xl border border-cream-300/70 bg-cream-50 p-5">
      <div className="flex items-center justify-between gap-3">
        <p className="text-sm font-medium text-charcoal-500">{label}</p>
        {Icon && (
          <Icon
            className={cn('size-5', tone === 'warning' ? 'text-orange-700' : 'text-charcoal-400')}
            aria-hidden="true"
          />
        )}
      </div>
      <p
        className={cn(
          'mt-2 font-display text-3xl font-semibold tabular-nums',
          tone === 'warning' ? 'text-orange-700' : 'text-charcoal-900',
        )}
      >
        {value}
      </p>
      {hint && <p className="mt-1 text-xs text-charcoal-500">{hint}</p>}
    </div>
  )
}

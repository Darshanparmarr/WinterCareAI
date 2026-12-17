import { cn } from '../../utils/cn'

/** Pill-style filter buttons with counts. `tabs` = [{ value, label, count }]. */
export default function FilterTabs({ tabs, value, onChange, label = 'Filter' }) {
  return (
    <div role="group" aria-label={label} className="flex flex-wrap gap-2">
      {tabs.map((tab) => {
        const active = tab.value === value
        return (
          <button
            key={tab.value}
            type="button"
            aria-pressed={active}
            onClick={() => onChange(tab.value)}
            className={cn(
              'inline-flex items-center gap-2 rounded-full px-3.5 py-1.5 text-sm font-medium transition-colors',
              'focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-orange-700',
              active ? 'bg-charcoal-900 text-cream-50' : 'bg-white text-charcoal-700 ring-1 ring-cream-300 hover:bg-cream-50',
            )}
          >
            {tab.label}
            {tab.count !== undefined && (
              <span
                className={cn(
                  'rounded-full px-1.5 text-xs tabular-nums',
                  active ? 'bg-white/15 text-cream-50' : 'bg-cream-200 text-charcoal-700',
                )}
              >
                {tab.count}
              </span>
            )}
          </button>
        )
      })}
    </div>
  )
}

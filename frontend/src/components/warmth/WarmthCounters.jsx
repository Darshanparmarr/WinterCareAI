import { Boxes, HandHeart, PackageCheck, ThermometerSnowflake, Truck, Users } from 'lucide-react'
import { cn } from '../../utils/cn'
import { formatNumber } from '../../utils/format'

function Counter({ icon: Icon, label, value, hint }) {
  return (
    <div className="rounded-xl border border-cream-300/70 bg-white/70 px-3.5 py-3">
      <dt className="flex items-center gap-1.5 text-xs font-medium text-charcoal-500">
        <Icon className="size-3.5 shrink-0 text-charcoal-400" aria-hidden="true" />
        {label}
      </dt>
      <dd className="mt-1 font-display text-2xl leading-tight font-semibold text-charcoal-900 tabular-nums">{formatNumber(value)}</dd>
      {hint && <dd className="text-[11px] leading-snug text-charcoal-500">{hint}</dd>}
    </div>
  )
}

/** The Warmth Map's headline numbers: where donated items are, and who is still waiting. */
export default function WarmthCounters({ totals, whatIf = false, className }) {
  return (
    <dl className={cn('grid grid-cols-2 gap-2.5', className)}>
      <Counter icon={PackageCheck} label="Items delivered" value={totals.units_delivered} hint="to relief organizations" />
      <Counter icon={Truck} label="On the way" value={totals.units_on_the_way} hint="approved, not yet delivered" />
      <Counter
        icon={HandHeart}
        label="Still needed"
        value={totals.units_needed}
        hint={`${totals.open_requests} open ${totals.open_requests === 1 ? 'request' : 'requests'}`}
      />
      <Counter icon={Users} label="People waiting" value={totals.people_waiting} hint="reported by open requests" />
      <Counter icon={Boxes} label="In stock" value={totals.units_in_stock} hint="donated, ready to allocate" />
      <Counter
        icon={ThermometerSnowflake}
        label={whatIf ? 'Cold-wave cities (what-if)' : 'Cities in a cold wave'}
        value={totals.cities_in_cold_wave}
        hint={`${totals.cities_on_watch} more on watch`}
      />
    </dl>
  )
}

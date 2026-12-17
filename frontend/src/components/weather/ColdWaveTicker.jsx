import { CloudOff, Radar } from 'lucide-react'
import { Link } from 'react-router'
import { useApiResource } from '../../hooks/useApiResource'
import { getColdOutlook } from '../../services/weatherService'
import { cn } from '../../utils/cn'
import { COLD_WAVE_LEVELS, formatSpell, formatTemp, isAlert } from '../../utils/coldwave'

const SHORT_SOURCE = { live: 'Live forecast', demo: 'Demo data', typical: 'No forecast' }

/** Where the forecast comes from, always visible next to it (shortened on small screens). */
export function SourceTag({ outlook, className }) {
  const styles = {
    live: 'bg-emerald-50 text-emerald-800 ring-emerald-200',
    demo: 'bg-amber-100 text-amber-900 ring-amber-300',
    typical: 'bg-cream-200 text-charcoal-700 ring-cream-300',
  }
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-[11px] font-medium whitespace-nowrap ring-1 ring-inset',
        styles[outlook.source],
        className,
      )}
    >
      {outlook.source === 'live' && <span className="size-1.5 rounded-full bg-emerald-500" aria-hidden="true" />}
      <span className="md:hidden">{SHORT_SOURCE[outlook.source]}</span>
      <span className="hidden md:inline">{outlook.source_label}</span>
    </span>
  )
}

function AlertItem({ city }) {
  const meta = COLD_WAVE_LEVELS[city.level]
  const Icon = meta.icon
  return (
    <span className="inline-flex items-center gap-1.5 whitespace-nowrap">
      <Icon
        className={cn('size-3.5', city.level === 'severe_cold_wave' ? 'text-red-700' : city.level === 'cold_wave' ? 'text-orange-700' : 'text-amber-700')}
        aria-hidden="true"
      />
      <span className="font-semibold text-charcoal-900">{city.city}</span>
      <span className="text-charcoal-700">
        {meta.label.toLowerCase()}, down to {formatTemp(city.spell.low_c)}, {formatSpell(city.spell)}
      </span>
    </span>
  )
}

/**
 * Cold-Wave Radar strip at the top of every signed-in page: the cities where a cold wave or
 * watch is forecast, scrolling (static and scrollable for reduced motion), with the source.
 */
export default function ColdWaveTicker() {
  const { data } = useApiResource(getColdOutlook, 'cold-outlook')
  if (!data || data.mode === 'off') return null

  const alerts = data.cities.filter((city) => isAlert(city.level))
  const coldest = data.cities.reduce((a, b) => ((b.coldest?.low_c ?? Infinity) < (a.coldest?.low_c ?? Infinity) ? b : a))

  let content
  if (data.source === 'typical') {
    content = (
      <p className="flex items-center gap-1.5 truncate text-amber-900" title={data.note ?? undefined}>
        <CloudOff className="size-3.5 shrink-0" aria-hidden="true" />
        Live forecast unavailable. {data.note}
      </p>
    )
  } else if (alerts.length === 0) {
    content = (
      <p className="truncate text-charcoal-700">
        No cold wave in the {data.nights}-night forecast for the {data.cities.length} cities covered.
        {coldest?.coldest && ` Coldest: ${coldest.city}, ${formatTemp(coldest.coldest.low_c)}.`}
      </p>
    )
  } else {
    const items = alerts.map((city) => (
      <li key={city.city} className="flex items-center gap-6 pr-6">
        <AlertItem city={city} />
        <span className="text-charcoal-300" aria-hidden="true">
          •
        </span>
      </li>
    ))
    content = (
      <div className="overflow-hidden mask-x-from-95% motion-reduce:overflow-x-auto">
        <div
          className="flex w-max motion-safe:animate-ticker hover:[animation-play-state:paused]"
          style={{ animationDuration: `${Math.max(24, alerts.length * 7)}s` }}
        >
          <ul className="flex" aria-label="Cities with a cold wave or watch">
            {items}
          </ul>
          {/* Second copy makes the loop seamless; hidden from screen readers and without motion. */}
          <ul className="flex motion-reduce:hidden" aria-hidden="true">
            {items}
          </ul>
        </div>
      </div>
    )
  }

  return (
    <section aria-label="Cold-wave alerts" className="border-b border-frost-200 bg-frost-50/80">
      <div className="mx-auto flex max-w-6xl items-center gap-3 px-5 py-2 text-xs sm:px-8">
        <Link
          to={{ pathname: '/app', hash: '#cold-wave-radar' }}
          className="inline-flex shrink-0 items-center gap-1.5 rounded font-semibold text-frost-700 hover:text-charcoal-900 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-orange-700"
        >
          <Radar className="size-4" aria-hidden="true" />
          <span className="hidden sm:inline">Cold-Wave Radar</span>
        </Link>
        <SourceTag outlook={data} className="shrink-0" />
        <div className="min-w-0 flex-1">{content}</div>
      </div>
    </section>
  )
}

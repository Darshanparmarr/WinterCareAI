import { ExternalLink, MountainSnow, Radar } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { useLocation } from 'react-router'
import { useApiResource } from '../../hooks/useApiResource'
import { getColdOutlook } from '../../services/weatherService'
import { cn } from '../../utils/cn'
import { COLD_WAVE_LEVELS, formatNight, formatTemp, isAlert, nightCellClass, nightParts } from '../../utils/coldwave'
import { formatDateTime } from '../../utils/format'
import Alert from '../ui/Alert'
import Card from '../ui/Card'
import ColdWaveBadge from './ColdWaveBadge'
import { SourceTag } from './ColdWaveTicker'

const DEFAULT_ROWS = 6

function NightCell({ night, city }) {
  const meta = COLD_WAVE_LEVELS[night.level]
  const departure = night.departure_c < 0 ? `${formatTemp(-night.departure_c)} below` : `${formatTemp(night.departure_c)} above`
  const description = `${city}, ${formatNight(night.date)}: low ${formatTemp(night.low_c)}, ${departure} the typical January low. ${
    night.level === 'normal' ? 'Below cold-wave criteria.' : `Meets IMD ${meta.label.toLowerCase()} criteria.`
  }`
  return (
    <td className="p-0.5">
      <span
        className={cn(
          'block min-w-12 rounded-md px-1.5 py-1.5 text-center text-xs font-medium tabular-nums transition hover:ring-2 hover:ring-charcoal-900/30',
          nightCellClass(night.level),
        )}
        title={description}
      >
        <span aria-hidden="true">{formatTemp(night.low_c, { unit: false })}</span>
        <span className="sr-only">{description}</span>
      </span>
    </td>
  )
}

function Legend() {
  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5 text-xs text-charcoal-500">
      <span>Night-time low, °C:</span>
      {[
        ['normal', 'below cold-wave criteria'],
        ['cold_wave', 'meets IMD cold-wave criteria'],
        ['severe_cold_wave', 'meets severe criteria'],
      ].map(([level, text]) => (
        <span key={level} className="inline-flex items-center gap-1.5">
          <span className={cn('h-3 w-5 rounded-sm', nightCellClass(level))} aria-hidden="true" />
          {text}
        </span>
      ))}
    </div>
  )
}

/**
 * Dashboard panel: every city's night-time lows for the forecast window, read with IMD's
 * cold-wave criteria. Cities with a cold wave or watch first; the rest behind a toggle.
 */
export default function ColdWaveRadar({ isAdmin = false }) {
  const { data, error } = useApiResource(getColdOutlook, 'cold-outlook')
  const [showAll, setShowAll] = useState(false)
  const ref = useRef(null)
  const { hash } = useLocation()

  // The ticker links here (/app#cold-wave-radar).
  useEffect(() => {
    if (data && hash === '#cold-wave-radar') ref.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }, [data, hash])

  if (error) return null // the ticker and the rest of the dashboard do not depend on it
  if (!data) {
    return <Card className="h-40 animate-pulse p-6" aria-hidden="true" />
  }

  const forecast = data.source !== 'typical'
  const alerts = data.cities.filter((city) => isAlert(city.level))
  const rows = showAll ? data.cities : data.cities.slice(0, Math.max(alerts.length, DEFAULT_ROWS))
  const nightDates = data.cities.find((city) => city.nights.length)?.nights.map((night) => night.date) ?? []
  const counts = data.counts

  return (
    <Card as="section" ref={ref} id="cold-wave-radar" aria-labelledby="cold-wave-radar-heading" className="scroll-mt-6 p-5 sm:p-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 id="cold-wave-radar-heading" className="flex items-center gap-2 font-display text-xl font-semibold text-charcoal-900">
            <Radar className="size-5 text-frost-700" aria-hidden="true" />
            Cold-Wave Radar
          </h2>
          <p className="mt-1 max-w-2xl text-sm text-charcoal-500">
            {forecast
              ? `The next ${data.nights} nights in every city WinterCare covers, read with the India Meteorological Department's cold-wave criteria. A forecast cold wave raises the AI priority of requests from that city.`
              : 'No forecast is in use, so request priority uses each city’s typical January low.'}
          </p>
        </div>
        <SourceTag outlook={data} />
      </div>

      {data.note && (
        <Alert tone="warning" className="mt-4">
          {data.note}
        </Alert>
      )}
      {!forecast && !data.note && isAdmin && (
        <p className="mt-3 text-xs text-charcoal-500">
          Set <code className="rounded bg-cream-200 px-1">WEATHER=live</code> (Open-Meteo) or{' '}
          <code className="rounded bg-cream-200 px-1">WEATHER=demo</code> in backend/.env to switch the radar on.
        </p>
      )}

      {forecast && (
        <>
          <p className="mt-4 text-sm text-charcoal-700">
            {alerts.length === 0 ? (
              `No cold wave forecast in any of the ${data.cities.length} cities.`
            ) : (
              <>
                <strong className="font-semibold text-charcoal-900 tabular-nums">{counts.severe_cold_wave}</strong>{' '}
                {counts.severe_cold_wave === 1 ? 'city' : 'cities'} with a severe cold wave,{' '}
                <strong className="font-semibold text-charcoal-900 tabular-nums">{counts.cold_wave}</strong> with a cold
                wave and <strong className="font-semibold text-charcoal-900 tabular-nums">{counts.watch}</strong> on watch,
                out of {data.cities.length}.
              </>
            )}
          </p>

          {/* relative: keeps the cells' screen-reader text (position: absolute) inside the scroller. */}
          <div className="relative mt-4 overflow-x-auto">
            <table className="w-full border-separate border-spacing-y-1 text-left text-sm">
              <caption className="sr-only">
                Forecast night-time lows by city for the next {data.nights} nights, with the cold-wave level of each city.
              </caption>
              <thead>
                <tr className="text-xs text-charcoal-500">
                  <th scope="col" className="w-px pr-3 pb-1 font-medium">
                    City
                  </th>
                  <th scope="col" className="w-px pr-3 pb-1 font-medium">
                    Outlook
                  </th>
                  {nightDates.map((date) => {
                    const { weekday, day } = nightParts(date)
                    return (
                      <th key={date} scope="col" className="px-0.5 pb-1 text-center font-medium">
                        <span className="block">{weekday}</span>
                        <span className="block text-charcoal-400 tabular-nums">{day}</span>
                      </th>
                    )
                  })}
                </tr>
              </thead>
              <tbody>
                {rows.map((city) => (
                  <tr key={city.city}>
                    <th scope="row" className="pr-3 align-middle font-medium whitespace-nowrap text-charcoal-900">
                      <span className="inline-flex items-center gap-1.5">
                        {city.city}
                        {city.hilly && (
                          <span title="Hilly: IMD's hill criteria apply">
                            <MountainSnow className="size-3.5 text-charcoal-400" aria-hidden="true" />
                            <span className="sr-only">(hills)</span>
                          </span>
                        )}
                      </span>
                      <span className="block text-xs font-normal text-charcoal-500">
                        typical {formatTemp(city.normal_low_c)}
                      </span>
                    </th>
                    <td className="pr-3 align-middle whitespace-nowrap" title={city.summary}>
                      {isAlert(city.level) ? (
                        <ColdWaveBadge outlook={city} showDates={false} showSource={false} />
                      ) : (
                        <span className="text-xs text-charcoal-500">No cold wave</span>
                      )}
                    </td>
                    {city.nights.map((night) => (
                      <NightCell key={night.date} night={night} city={city.city} />
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
            <Legend />
            {data.cities.length > rows.length || showAll ? (
              <button
                type="button"
                onClick={() => setShowAll((value) => !value)}
                className="rounded text-xs font-semibold text-orange-700 hover:text-orange-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-orange-700"
              >
                {showAll ? 'Show fewer cities' : `Show all ${data.cities.length} cities`}
              </button>
            ) : null}
          </div>
        </>
      )}

      <p className="mt-4 border-t border-cream-300/70 pt-3 text-xs leading-relaxed text-charcoal-500">
        A cold wave needs IMD&rsquo;s criteria on two nights in a row (plains: low of 10&nbsp;°C or less and 4.5&nbsp;°C
        below normal, or 4&nbsp;°C or less; hills above 1,000&nbsp;m: 0&nbsp;°C or less and 4.5&nbsp;°C below normal).
        &ldquo;Normal&rdquo; here is the city&rsquo;s typical January low. This is WinterCare&rsquo;s reading of a
        forecast, not an official IMD warning.{' '}
        <a href={data.criteria.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-0.5 font-medium text-frost-700 underline-offset-2 hover:underline">
          IMD criteria
          <ExternalLink className="size-3" aria-hidden="true" />
        </a>
        {data.attribution && (
          <>
            {' · '}
            <a href={data.attribution.url} target="_blank" rel="noreferrer" className="font-medium text-frost-700 underline-offset-2 hover:underline">
              {data.attribution.text}
            </a>{' '}
            (
            <a href={data.attribution.license_url} target="_blank" rel="noreferrer" className="underline-offset-2 hover:underline">
              {data.attribution.license}
            </a>
            ){data.fetched_at && `, fetched ${formatDateTime(data.fetched_at)}`}
          </>
        )}
      </p>
    </Card>
  )
}

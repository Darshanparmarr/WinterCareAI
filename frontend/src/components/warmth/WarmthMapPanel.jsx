import { ArrowDown, ArrowRight, ArrowUp, FlaskConical, Map as MapIcon, RotateCcw } from 'lucide-react'
import { useEffect, useId, useState } from 'react'
import { Link } from 'react-router'
import { useApiResource } from '../../hooks/useApiResource'
import { getPublicWarmthMap, getWarmthMap } from '../../services/warmthService'
import { cn } from '../../utils/cn'
import { formatTemp } from '../../utils/coldwave'
import Alert from '../ui/Alert'
import Card from '../ui/Card'
import { SourceTag } from '../weather/ColdWaveTicker'
import WarmthCounters from './WarmthCounters'
import WarmthMap from './WarmthMap'

const REFRESH_MS = 60_000
const MAX_COLDER_BY = 8
const SHIFT_ROWS = 6

const capitalize = (text) => text.charAt(0).toUpperCase() + text.slice(1)

const timeFormatter = new Intl.DateTimeFormat('en-IN', { hour: 'numeric', minute: '2-digit' })

/** What the what-if subtracts from: the forecast in use, or the typical lows when there is none. */
function baseline(source) {
  if (source === 'live') return 'the live forecast'
  if (source === 'demo') return 'the demo forecast'
  return 'each city’s typical January low'
}

/** Debounce a value: the slider moves freely, the map is re-computed once it settles. */
function useSettled(value, delay) {
  const [settled, setSettled] = useState(value)
  useEffect(() => {
    const timer = setTimeout(() => setSettled(value), delay)
    return () => clearTimeout(timer)
  }, [value, delay])
  return settled
}

function WhatIfControl({ value, onChange, source, busy }) {
  const id = useId()
  return (
    <div className="rounded-xl border border-dashed border-frost-400 bg-frost-50/70 p-4">
      <div className="flex items-baseline justify-between gap-3">
        <label htmlFor={id} className="flex items-center gap-1.5 text-sm font-semibold text-charcoal-900">
          <FlaskConical className="size-4 text-frost-700" aria-hidden="true" />
          What if it gets colder?
        </label>
        <output htmlFor={id} className="font-display text-lg font-semibold text-charcoal-900 tabular-nums" aria-live="polite">
          {value ? `${formatTemp(-value)}` : 'Off'}
        </output>
      </div>
      <input
        id={id}
        type="range"
        min="0"
        max={MAX_COLDER_BY}
        step="1"
        value={value}
        onChange={(event) => onChange(Number(event.target.value))}
        aria-describedby={`${id}-help`}
        aria-valuetext={value ? `${value} degrees colder` : 'Off: as forecast'}
        className="mt-3 w-full accent-orange-700"
      />
      <div className="flex justify-between text-[11px] text-charcoal-400" aria-hidden="true">
        <span>As forecast</span>
        <span>{MAX_COLDER_BY} °C colder</span>
      </div>
      <p id={`${id}-help`} className="mt-2 text-xs leading-relaxed text-charcoal-500">
        Makes every night in every city colder than {baseline(source)}, then re-reads the cold-wave criteria and re-scores
        open requests. <strong className="font-semibold text-charcoal-700">Nothing is saved</strong>: real priorities and
        allocations do not change.
      </p>
      <div className="mt-2 flex min-h-6 items-center justify-between gap-3">
        <span className="text-xs text-charcoal-500" aria-live="polite">
          {busy ? 'Re-computing…' : ''}
        </span>
        {value > 0 && (
          <button
            type="button"
            onClick={() => onChange(0)}
            className="inline-flex items-center gap-1 rounded text-xs font-semibold text-orange-700 hover:text-orange-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-orange-700"
          >
            <RotateCcw className="size-3.5" aria-hidden="true" />
            Back to the forecast
          </button>
        )}
      </div>
    </div>
  )
}

function RankShift({ row }) {
  const moved = row.rank_now - row.rank_what_if
  if (!moved) return <span className="text-xs text-charcoal-400">same place</span>
  const Icon = moved > 0 ? ArrowUp : ArrowDown
  return (
    <span className={cn('inline-flex items-center gap-0.5 text-xs font-semibold tabular-nums', moved > 0 ? 'text-charcoal-900' : 'text-charcoal-500')}>
      <Icon className="size-3.5" aria-hidden="true" />
      {Math.abs(moved)}
      <span className="sr-only">{moved > 0 ? ' places up' : ' places down'}</span>
    </span>
  )
}

/** Admins, under a what-if: the order AI matching would serve open requests in. */
function PriorityShifts({ rows }) {
  const moved = rows.filter((row) => row.rank_now !== row.rank_what_if || row.level_now !== row.level_what_if).length
  return (
    <div>
      <h3 className="text-sm font-semibold text-charcoal-900">Matching order under the what-if</h3>
      <p className="mt-0.5 text-xs text-charcoal-500">
        {moved ? `${moved} of ${rows.length} open requests change place or priority level.` : 'No open request changes place.'}
      </p>
      <ol className="mt-2.5 divide-y divide-cream-200">
        {rows.slice(0, SHIFT_ROWS).map((row) => {
          const delta = Math.round(row.score_what_if - row.score_now)
          return (
            <li key={row.request_id} className="flex items-start gap-3 py-2">
              <span className="w-5 pt-0.5 text-right font-display text-sm font-semibold text-charcoal-900 tabular-nums">
                {row.rank_what_if}
              </span>
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-medium text-charcoal-900" title={row.title}>
                  {row.title}
                </p>
                <p className="mt-0.5 text-xs text-charcoal-500 tabular-nums">
                  {row.city} · was #{row.rank_now} · AI score {Math.round(row.score_now)} → {Math.round(row.score_what_if)}
                  {delta ? ` (${delta > 0 ? '+' : ''}${delta})` : ''}
                  {row.level_now !== row.level_what_if && (
                    <strong className="font-semibold text-charcoal-800">
                      {' '}
                      · {capitalize(row.level_now)} → {capitalize(row.level_what_if)}
                    </strong>
                  )}
                </p>
              </div>
              <RankShift row={row} />
            </li>
          )
        })}
      </ol>
      {rows.length > SHIFT_ROWS && (
        <p className="mt-1 text-xs text-charcoal-400">and {rows.length - SHIFT_ROWS} more further down</p>
      )}
    </div>
  )
}

function Footer({ data, isAdmin }) {
  const { attribution } = data.weather
  return (
    <p className="mt-4 border-t border-cream-300/70 pt-3 text-xs leading-relaxed text-charcoal-500">
      Updated {timeFormatter.format(new Date(data.generated_at))}, refreshes every minute.{' '}
      {isAdmin
        ? 'Dotted lines are AI recommendations waiting for your approval; nothing moves until an admin approves it.'
        : 'Lines show approved allocations only.'}
      {attribution && (
        <>
          {' '}
          <a href={attribution.url} target="_blank" rel="noreferrer" className="font-medium text-frost-700 underline-offset-2 hover:underline">
            {attribution.text}
          </a>{' '}
          (
          <a href={attribution.license_url} target="_blank" rel="noreferrer" className="underline-offset-2 hover:underline">
            {attribution.license}
          </a>
          ).
        </>
      )}
    </p>
  )
}

/**
 * Dashboard panel: the Warmth Map beside live counters. Admins also see AI-proposed flows and
 * can run a what-if cold snap, which re-computes cold-wave levels and priorities without saving.
 */
export default function WarmthMapPanel({ isAdmin = false }) {
  const [colderBy, setColderBy] = useState(0)
  const settledColderBy = useSettled(colderBy, 300)
  const { data, error, reload } = useApiResource(
    () => (isAdmin ? getWarmthMap(settledColderBy) : getPublicWarmthMap()),
    `warmth-map:${isAdmin ? 'admin' : 'public'}:${settledColderBy}`,
  )

  // Live counters: re-fetch every minute while the tab is visible (the last data stays on screen).
  useEffect(() => {
    const timer = setInterval(() => {
      if (document.visibilityState === 'visible') reload()
    }, REFRESH_MS)
    return () => clearInterval(timer)
  }, [reload])

  if (!data) {
    if (error) return null // the rest of the dashboard does not depend on it
    return <Card className="h-[32rem] animate-pulse p-6" aria-hidden="true" />
  }

  const whatIf = data.colder_by > 0
  const proposed = data.flows.filter((flow) => flow.status === 'proposed').length

  return (
    <Card as="section" aria-labelledby="warmth-map-heading" className="p-5 sm:p-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 id="warmth-map-heading" className="flex items-center gap-2 font-display text-xl font-semibold text-charcoal-900">
            <MapIcon className="size-5 text-orange-700" aria-hidden="true" />
            Warmth Map
          </h2>
          <p className="mt-1 max-w-2xl text-sm text-charcoal-500">
            Where donated items have gone, where they are going, and which cities still need them, against each city&rsquo;s
            cold-wave outlook.
          </p>
        </div>
        <SourceTag outlook={data.weather} />
      </div>

      {data.weather.note && (
        <Alert tone="warning" className="mt-4">
          {data.weather.note}
        </Alert>
      )}
      {error && (
        <Alert tone="error" className="mt-4">
          Could not refresh the Warmth Map. Showing the last update.
        </Alert>
      )}

      <div className="mt-5 grid gap-6 lg:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)]">
        <div className="min-w-0">
          {whatIf && (
            <p className="mb-2 flex items-start gap-2 rounded-xl bg-charcoal-900 px-3 py-2 text-xs text-cream-50" role="status">
              <FlaskConical className="mt-0.5 size-3.5 shrink-0 text-amber-300" aria-hidden="true" />
              <span>
                <strong className="font-semibold">What-if:</strong> every night {formatTemp(data.colder_by)} colder than{' '}
                {baseline(data.weather.source)}. Nothing is saved.
              </span>
            </p>
          )}
          <WarmthMap data={data} className={cn('transition-opacity', colderBy !== data.colder_by && 'opacity-60')} />
        </div>

        <div className="flex min-w-0 flex-col gap-5">
          <WarmthCounters totals={data.totals} whatIf={whatIf} />
          {isAdmin && proposed > 0 && !whatIf && (
            <Link
              to="/app/matching"
              className="inline-flex items-center gap-1.5 self-start rounded text-sm font-semibold text-orange-700 hover:text-orange-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-orange-700"
            >
              Review {proposed} AI {proposed === 1 ? 'proposal' : 'proposals'} in AI matching
              <ArrowRight className="size-4" aria-hidden="true" />
            </Link>
          )}
          {isAdmin && (
            <WhatIfControl value={colderBy} onChange={setColderBy} source={data.weather.source} busy={colderBy !== data.colder_by} />
          )}
          {isAdmin && data.what_if && <PriorityShifts rows={data.what_if} />}
        </div>
      </div>

      <Footer data={data} isAdmin={isAdmin} />
    </Card>
  )
}

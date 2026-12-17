import { Check, Sparkles } from 'lucide-react'
import { useApiResource } from '../../hooks/useApiResource'
import { getDonationJourney } from '../../services/donationService'
import { cn } from '../../utils/cn'
import { formatTemp } from '../../utils/coldwave'
import { getErrorMessage } from '../../utils/errors'
import { formatDateTime, formatKm, formatNumber } from '../../utils/format'
import Alert from '../ui/Alert'
import StatusBadge from '../ui/StatusBadge'
import ColdWaveBadge from '../weather/ColdWaveBadge'

function people(count) {
  return `${formatNumber(count)} ${count === 1 ? 'person' : 'people'}`
}

/** "40 delivered · 20 on the way · 5 in stock for the next match" */
function totalsLine(totals) {
  return [
    totals.delivered > 0 && `${formatNumber(totals.delivered)} delivered`,
    totals.on_the_way > 0 && `${formatNumber(totals.on_the_way)} on the way`,
    totals.waiting_for_pickup > 0 && `${formatNumber(totals.waiting_for_pickup)} waiting for pickup`,
    totals.in_stock > 0 && `${formatNumber(totals.in_stock)} in stock for the next match`,
  ]
    .filter(Boolean)
    .join(' · ')
}

/** One step: done (with its time), next, or still to come. */
function Step({ label, at, next = false, children }) {
  const done = Boolean(at)
  return (
    <li className="relative flex items-start gap-3">
      <span
        className={cn(
          'relative z-10 mt-0.5 grid size-5 shrink-0 place-items-center rounded-full',
          done && 'bg-amber-400 text-charcoal-900',
          !done && next && 'bg-white ring-2 ring-orange-700',
          !done && !next && 'bg-cream-200 ring-1 ring-cream-300',
        )}
        aria-hidden="true"
      >
        {done && <Check className="size-3" />}
      </span>
      <div className="min-w-0 flex-1 text-sm">
        <p className={done ? 'text-charcoal-900' : 'text-charcoal-500'}>
          <span className="sr-only">{done ? 'Done: ' : next ? 'Next: ' : 'Not yet: '}</span>
          {label}
          {done && (
            <time dateTime={at} className="ml-2 text-xs whitespace-nowrap text-charcoal-500">
              {formatDateTime(at)}
            </time>
          )}
          {!done && next && (
            <span className="ml-2 text-xs font-semibold text-orange-800" aria-hidden="true">
              Next
            </span>
          )}
        </p>
        {children}
      </div>
    </li>
  )
}

/** Why WinterCare AI sent the items here, as it saw it when it matched them. */
function WhyHere({ why, city }) {
  const cold = why.cold_outlook
  const coldWave = cold && cold.level !== 'normal'
  return (
    <div className="mt-3 rounded-lg bg-frost-50 px-3 py-2.5 ring-1 ring-frost-100 ring-inset">
      <p className="flex items-center gap-1.5 text-xs font-semibold tracking-wide text-frost-700 uppercase">
        <Sparkles className="size-3.5" aria-hidden="true" />
        Why WinterCare AI sent it here
      </p>
      {coldWave && (
        <p className="mt-2 flex flex-wrap items-center gap-x-2 gap-y-1 text-sm text-charcoal-800">
          <span>When it was matched, the forecast for {city} showed</span>
          <ColdWaveBadge outlook={cold} showDates={false} />
          {cold.coldest_low_c != null && <span>with lows down to {formatTemp(cold.coldest_low_c)}.</span>}
        </p>
      )}
      {why.priority_summary && <p className="mt-1.5 text-sm text-charcoal-800">{why.priority_summary}</p>}
      <details className="group mt-1.5 text-sm">
        <summary className="cursor-pointer text-xs font-medium text-orange-800 hover:underline">How the match was made</summary>
        <p className="mt-1.5 text-charcoal-700">
          {why.explanation} Match score {Math.round(why.score)}/100. An administrator reviewed the match before anything moved.
        </p>
      </details>
    </div>
  )
}

function RouteCard({ route, pickupCity }) {
  const nextIndex = route.steps.findIndex((step) => !step.at)
  return (
    <article className="rounded-xl bg-white p-4 shadow-sm ring-1 ring-cream-200">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <h4 className="font-medium text-charcoal-900">
          {formatNumber(route.quantity)} {route.label.toLowerCase()} to {route.organization_name}, {route.city}
        </h4>
        <StatusBadge status={route.status} />
      </div>
      <p className="mt-1 text-sm text-charcoal-600">
        For “{route.request_title}”
        {route.people_affected ? `, a request serving ${people(route.people_affected)}` : ''} ·{' '}
        {formatKm(route.distance_km)} from {pickupCity}
      </p>
      {route.why && <WhyHere why={route.why} city={route.city} />}
      <ol className="relative mt-4 space-y-2.5 before:absolute before:top-2 before:bottom-2 before:left-2.5 before:w-px before:bg-cream-300">
        {route.steps.map((step, index) => (
          <Step key={step.key} label={step.label} at={step.at} next={index === nextIndex} />
        ))}
      </ol>
    </article>
  )
}

/**
 * Donor Warmth Journey: where each part of a donation went, why WinterCare AI sent it there
 * (the request's priority and its city's cold-wave outlook when matched) and every step so far.
 * `version` changes when the donation changes, so the journey is fetched again.
 */
export default function DonationJourney({ donationId, version, id }) {
  const { data: journey, error } = useApiResource(() => getDonationJourney(donationId), `journey:${donationId}:${version}`)

  if (error) {
    return (
      <div id={id} className="mt-3">
        <Alert tone="error">{getErrorMessage(error, 'The journey could not be loaded. Please try again.')}</Alert>
      </div>
    )
  }
  if (!journey) {
    return (
      <p id={id} className="mt-3 text-sm text-charcoal-500" role="status">
        Loading the journey…
      </p>
    )
  }

  const { totals } = journey
  const summary = totalsLine(totals)
  return (
    <div id={id} className="mt-3">
      {summary && <p className="text-sm font-medium text-charcoal-900">{summary}</p>}
      {totals.people_reached > 0 && (
        <p className="mt-0.5 text-sm text-charcoal-700">
          {totals.requests_reached === 1
            ? `Delivered to a request serving ${people(totals.people_reached)}, as its organization reported.`
            : `Delivered to ${totals.requests_reached} requests serving ${people(totals.people_reached)}, as their organizations reported.`}
        </p>
      )}
      <ol className="relative mt-4 space-y-4 before:absolute before:top-2 before:bottom-2 before:left-2.5 before:w-px before:bg-emerald-200">
        <Step label={`Pledged in ${journey.pickup_city}`} at={journey.pledged_at} />
        {journey.reviewed_at && <Step label="Approved and added to WinterCare's stock" at={journey.reviewed_at} />}
        {journey.routes.map((route) => (
          <li key={route.id} className="relative pl-4 sm:pl-8">
            <RouteCard route={route} pickupCity={journey.pickup_city} />
          </li>
        ))}
      </ol>
      <p className="mt-3 text-xs text-charcoal-500">
        Volunteers and organization contacts stay private. Times are shown in your time zone.
      </p>
    </div>
  )
}

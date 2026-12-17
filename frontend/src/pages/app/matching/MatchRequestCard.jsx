import { CircleSlash, MapPin, PackageCheck, ShieldCheck, Sparkles, TriangleExclamationPoint, Users } from 'lucide-react'
import FactorBars from '../../../components/ai/FactorBars'
import PriorityBadge from '../../../components/ai/PriorityBadge'
import PriorityDetails from '../../../components/ai/PriorityDetails'
import ScoreBar from '../../../components/ai/ScoreBar'
import Badge from '../../../components/ui/Badge'
import Button from '../../../components/ui/Button'
import Card from '../../../components/ui/Card'
import StatusBadge, { UrgencyBadge } from '../../../components/ui/StatusBadge'
import ColdWaveBadge from '../../../components/weather/ColdWaveBadge'
import { useMeta } from '../../../hooks/useMeta'
import { cn } from '../../../utils/cn'
import { formatDate, formatDateTime, formatKm } from '../../../utils/format'

/** Per item: delivered, reserved (approved), AI-recommended (pending) and not covered. */
function CoverageBars({ request }) {
  const { labels } = useMeta()
  const pendingByItem = {}
  for (const rec of request.recommendations) {
    pendingByItem[rec.request_item_id] = (pendingByItem[rec.request_item_id] ?? 0) + rec.quantity
  }
  return (
    <ul className="space-y-3">
      {request.items.map((item) => {
        const requested = item.quantity_requested
        const delivered = item.quantity_fulfilled
        const reserved = item.quantity_allocated - item.quantity_fulfilled
        const recommended = Math.min(pendingByItem[item.id] ?? 0, requested - item.quantity_allocated)
        const uncovered = requested - item.quantity_allocated - recommended
        const pct = (n) => `${(n / requested) * 100}%`
        const parts = [
          delivered && `${delivered} delivered`,
          reserved && `${reserved} reserved`,
          recommended && `${recommended} AI-recommended`,
          uncovered && `${uncovered} not covered`,
        ].filter(Boolean)
        return (
          <li key={item.id}>
            <div className="flex flex-wrap items-baseline justify-between gap-x-3 text-sm">
              <span className="font-medium text-charcoal-900">
                {labels.category[item.category] ?? item.category}{' '}
                <span className="font-normal text-charcoal-500 tabular-nums">· {requested} needed</span>
              </span>
              <span className={cn('text-xs tabular-nums', uncovered ? 'text-orange-800' : 'text-charcoal-500')}>
                {parts.join(' · ')}
              </span>
            </div>
            <div className="mt-1.5 flex h-2.5 overflow-hidden rounded-full bg-cream-200" role="img" aria-label={`${labels.category[item.category]}: ${parts.join(', ')} of ${requested}`}>
              <div className="h-full bg-emerald-600" style={{ width: pct(delivered) }} />
              <div className="h-full bg-amber-400" style={{ width: pct(reserved) }} />
              <div className="h-full bg-[repeating-linear-gradient(135deg,#fb923c_0_4px,#fdba74_4px_8px)]" style={{ width: pct(recommended) }} />
            </div>
          </li>
        )
      })}
    </ul>
  )
}

function RecommendationRow({ rec, readOnly, busy, onApprove, onReject }) {
  const { donation } = rec
  return (
    <li className="rounded-2xl border border-cream-300/80 bg-white p-4 sm:p-5">
      <div className="flex flex-wrap items-start gap-x-4 gap-y-3">
        <span
          className={cn(
            'grid size-9 shrink-0 place-items-center rounded-xl text-sm font-semibold',
            rec.rank === 1 ? 'bg-amber-100 text-amber-900' : 'bg-cream-200 text-charcoal-700',
          )}
          aria-label={`Rank ${rec.rank}`}
        >
          {rec.rank}
        </span>
        <div className="min-w-0 flex-1">
          <p className="font-semibold text-charcoal-900">
            Allocate {rec.quantity} {rec.label.toLowerCase()}{' '}
            <span className="font-normal text-charcoal-500">from donation #{donation.id}</span>
          </p>
          <p className="mt-0.5 flex flex-wrap items-center gap-x-2 text-xs text-charcoal-500">
            {donation.donor_name && <span>{donation.donor_name}</span>}
            <span>{donation.condition_label}</span>
            <span className="inline-flex items-center gap-1">
              <MapPin className="size-3" aria-hidden="true" />
              {donation.pickup_city} · {formatKm(rec.distance_km)}
            </span>
            <span>{donation.available} available</span>
          </p>
        </div>
        <div className="flex items-center gap-3">
          <ScoreBar score={rec.score} />
          {readOnly ? (
            <Badge tone="amber">Awaiting admin approval</Badge>
          ) : (
            <div className="flex gap-2">
              <Button size="sm" disabled={busy || rec.stale} onClick={() => onApprove(rec)}>
                Approve
              </Button>
              <Button size="sm" variant="secondary" disabled={busy} onClick={() => onReject(rec)}>
                Reject
              </Button>
            </div>
          )}
        </div>
      </div>

      {rec.stale && (
        <p className="mt-3 flex items-center gap-2 rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-900">
          <TriangleExclamationPoint className="size-3.5 shrink-0" aria-hidden="true" />
          Stock or need changed since this was recommended. Run AI matching again before approving.
        </p>
      )}
      <p className="mt-3 rounded-xl bg-frost-50 px-3.5 py-2.5 text-sm leading-relaxed text-frost-700">
        <Sparkles className="mr-1.5 inline size-3.5 -translate-y-px" aria-hidden="true" />
        {rec.explanation}
      </p>
      <FactorBars factors={rec.factors} compact className="mt-3" />
    </li>
  )
}

function ExcludedRows({ summary }) {
  const rows = (summary?.items ?? []).flatMap((line) => line.excluded.map((e) => ({ ...e, label: line.label })))
  if (rows.length === 0) return null
  return (
    <div>
      <h4 className="text-xs font-semibold tracking-wide text-charcoal-500 uppercase">Not recommended</h4>
      <ul className="mt-2 space-y-2">
        {rows.map((row) => (
          <li key={`${row.donation_item_id}-${row.reason}`} className="flex gap-3 rounded-xl border border-dashed border-cream-300 px-3.5 py-2.5 text-charcoal-500">
            <CircleSlash className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
            <p className="text-xs leading-relaxed">
              <span className="font-medium text-charcoal-700">
                Donation #{row.donation_id}: {row.available} {row.label.toLowerCase()}
              </span>{' '}
              · {row.reason}
            </p>
          </li>
        ))}
      </ul>
    </div>
  )
}

function AllocationRows({ distributions }) {
  if (distributions.length === 0) return null
  return (
    <div>
      <h4 className="text-xs font-semibold tracking-wide text-charcoal-500 uppercase">Approved allocations</h4>
      <ul className="mt-2 divide-y divide-cream-200 rounded-xl border border-cream-300/70 bg-white">
        {distributions.map((d) => (
          <li key={d.id} className="flex flex-wrap items-center justify-between gap-2 px-3.5 py-2.5 text-sm">
            <span className="flex items-center gap-2 text-charcoal-800">
              <PackageCheck className="size-4 text-emerald-700" aria-hidden="true" />
              {d.quantity} {d.label.toLowerCase()} from donation #{d.donation.id}
              <span className="text-xs text-charcoal-500">({d.donation.pickup_city}, {formatKm(d.distance_km)})</span>
            </span>
            <span className="flex items-center gap-2 text-xs text-charcoal-500">
              {d.assignment && ['ASSIGNED', 'ACCEPTED', 'PICKED_UP', 'DELIVERED'].includes(d.assignment.status)
                ? `Volunteer: ${d.assignment.volunteer.full_name}`
                : d.status === 'ALLOCATED' && 'No volunteer yet'}
              <StatusBadge status={d.status} />
            </span>
          </li>
        ))}
      </ul>
    </div>
  )
}

/**
 * One relief request on the matching page: AI priority, item coverage, ranked recommendations
 * with explanations, excluded stock and approved allocations. `readOnly` for organizations.
 */
export default function MatchRequestCard({ request, rank, readOnly = false, busyKey, onApprove, onReject, onApproveAll }) {
  const pending = request.recommendations
  const approvable = pending.filter((r) => !r.stale)
  const allocated = request.items.reduce((sum, i) => sum + i.quantity_allocated, 0)
  const requested = request.items.reduce((sum, i) => sum + i.quantity_requested, 0)
  const remaining = request.items.reduce((sum, i) => sum + i.quantity_remaining, 0)
  const priority = request.priority

  return (
    <Card as="li" className="overflow-hidden">
      <div className="p-5 sm:p-6">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="flex min-w-0 gap-3">
            {rank && (
              <span className="grid size-10 shrink-0 place-items-center rounded-xl bg-charcoal-900 font-display text-lg font-semibold text-cream-50" title="Priority rank">
                {rank}
              </span>
            )}
            <div className="min-w-0">
              <h3 className="font-display text-lg font-semibold text-charcoal-900">
                <span className="text-charcoal-400">#{request.id}</span> {request.title}
              </h3>
              <p className="mt-0.5 flex flex-wrap items-center gap-x-2 text-xs text-charcoal-500">
                <span className="font-medium text-charcoal-700">{request.organization.name}</span>
                <span className="inline-flex items-center gap-1">
                  <MapPin className="size-3" aria-hidden="true" />
                  {request.city}
                </span>
                {request.people_affected && (
                  <span className="inline-flex items-center gap-1">
                    <Users className="size-3" aria-hidden="true" />
                    {request.people_affected} people
                  </span>
                )}
                <span>Submitted {formatDate(request.created_at)}</span>
              </p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {readOnly && <StatusBadge status={request.status} />}
            <UrgencyBadge urgency={request.urgency} />
            <ColdWaveBadge outlook={priority?.cold_outlook} />
            <PriorityBadge score={priority?.score} level={priority?.level} />
          </div>
        </div>

        <PriorityDetails priority={priority} className="mt-4" />

        <div className="mt-5">
          <CoverageBars request={request} />
        </div>
      </div>

      <div className="space-y-5 border-t border-cream-300/70 bg-cream-100/50 p-5 sm:p-6">
        {pending.length > 0 ? (
          <div>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h4 className="flex items-center gap-2 text-sm font-semibold text-charcoal-900">
                <Sparkles className="size-4 text-orange-600" aria-hidden="true" />
                {readOnly ? 'Recommended by WinterCare AI' : 'AI recommendations'}
                <span className="font-normal text-charcoal-500">
                  ({pending.length} {pending.length === 1 ? 'donation' : 'donations'})
                </span>
              </h4>
              {!readOnly && approvable.length > 1 && (
                <Button size="sm" variant="dark" disabled={Boolean(busyKey)} onClick={() => onApproveAll(request)}>
                  Approve all {approvable.length}
                </Button>
              )}
            </div>
            <ol className="mt-3 space-y-3">
              {pending.map((rec) => (
                <RecommendationRow
                  key={rec.id}
                  rec={rec}
                  readOnly={readOnly}
                  busy={Boolean(busyKey)}
                  onApprove={onApprove}
                  onReject={onReject}
                />
              ))}
            </ol>
          </div>
        ) : remaining === 0 ? (
          <p className="flex items-center gap-2 text-sm text-emerald-800">
            <ShieldCheck className="size-4" aria-hidden="true" />
            {allocated === requested ? 'Every requested item is allocated.' : 'Nothing left to match.'}
          </p>
        ) : request.matched_at ? (
          <p className="flex items-center gap-2 text-sm text-orange-800">
            <TriangleExclamationPoint className="size-4" aria-hidden="true" />
            No suitable stock for the remaining {remaining} {remaining === 1 ? 'item' : 'items'} at the last run.
          </p>
        ) : (
          <p className="text-sm text-charcoal-500">
            {readOnly ? 'Not matched yet. An administrator runs AI matching regularly.' : 'Not analysed yet. Run AI matching to get recommendations.'}
          </p>
        )}

        <ExcludedRows summary={request.match_summary} />
        <AllocationRows distributions={request.distributions} />

        {request.matched_at && (
          <p className="text-xs text-charcoal-400">Last analysed {formatDateTime(request.matched_at)}</p>
        )}
      </div>
    </Card>
  )
}

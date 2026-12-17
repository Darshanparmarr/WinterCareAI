import { CircleX, MapPin, ShieldCheck, Sparkles } from 'lucide-react'
import { cn } from '../../utils/cn'
import Badge from '../ui/Badge'

// Static illustration of a matching result (the "20 blankets" worked example) for the
// landing page. Real recommendations come from the AI matching engine (/app/matching).
const MATCHES = [
  { id: 'A', items: '15 blankets', condition: 'Good', distance: '4 km', score: 94, allocate: 15 },
  { id: 'B', items: '10 blankets', condition: 'Like new', distance: '9 km', score: 82, allocate: 5 },
]

function ScoreBar({ score }) {
  return (
    <div className="flex items-center gap-2">
      <div className="h-1.5 w-16 overflow-hidden rounded-full bg-cream-200" aria-hidden="true">
        <div className="h-full rounded-full bg-linear-to-r from-amber-400 to-orange-600" style={{ width: `${score}%` }} />
      </div>
      <span className="w-7 text-right text-sm font-semibold tabular-nums text-charcoal-900">{score}</span>
    </div>
  )
}

export default function MatchPreviewCard({ className }) {
  return (
    <div
      className={cn(
        'w-full max-w-md rounded-3xl border border-cream-300/80 bg-white/90 p-5 shadow-[0_24px_60px_-20px_rgba(120,72,20,0.35)] backdrop-blur sm:p-6',
        className,
      )}
      role="img"
      aria-label="Illustration: WinterCare AI recommends Donation A (15 blankets) and Donation B (5 of 10 blankets) to fulfill a request for 20 blankets, and excludes a donation of sweaters."
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="flex items-center gap-2 text-sm font-semibold whitespace-nowrap text-charcoal-900">
          <Sparkles className="size-4 text-orange-600" aria-hidden="true" />
          AI match recommendation
        </p>
        <Badge tone="neutral">Illustrative example</Badge>
      </div>

      <div className="mt-4 rounded-2xl bg-cream-100 p-4">
        <div className="flex items-start justify-between gap-3">
          <div>
            <p className="text-xs text-charcoal-500">Relief request</p>
            <p className="mt-0.5 font-display text-lg font-semibold text-charcoal-900">20 blankets</p>
            <p className="mt-1 flex items-center gap-1 text-xs text-charcoal-500">
              <MapPin className="size-3.5" aria-hidden="true" />
              Snowline Relief Collective
            </p>
          </div>
          <Badge tone="orange">High priority</Badge>
        </div>
      </div>

      <ul className="mt-4 space-y-2.5">
        {MATCHES.map((match, index) => (
          <li key={match.id} className="flex items-center justify-between gap-3 rounded-2xl border border-cream-300/70 p-3">
            <div className="flex items-center gap-3">
              <span
                className={cn(
                  'grid size-8 place-items-center rounded-lg text-sm font-semibold',
                  index === 0 ? 'bg-amber-100 text-amber-900' : 'bg-cream-200 text-charcoal-700',
                )}
              >
                {match.id}
              </span>
              <div>
                <p className="text-sm font-medium text-charcoal-900">{match.items}</p>
                <p className="text-xs text-charcoal-500">
                  {match.condition} · {match.distance} · allocate {match.allocate}
                </p>
              </div>
            </div>
            <ScoreBar score={match.score} />
          </li>
        ))}
        <li className="flex items-center gap-3 rounded-2xl border border-dashed border-cream-300 p-3 text-charcoal-400">
          <span className="grid size-8 place-items-center rounded-lg bg-cream-100 text-sm font-semibold">C</span>
          <div className="flex-1">
            <p className="text-sm font-medium line-through decoration-charcoal-300">5 woollen sweaters</p>
            <p className="flex items-center gap-1 text-xs">
              <CircleX className="size-3.5" aria-hidden="true" />
              Excluded: different item category
            </p>
          </div>
        </li>
      </ul>

      <div className="mt-4">
        <div className="flex justify-between text-xs font-medium text-charcoal-700">
          <span>Fulfillment</span>
          <span className="tabular-nums">20 / 20 blankets</span>
        </div>
        <div className="mt-1.5 flex h-2 overflow-hidden rounded-full bg-cream-200" aria-hidden="true">
          <div className="h-full bg-amber-500" style={{ width: '75%' }} />
          <div className="h-full bg-orange-600" style={{ width: '25%' }} />
        </div>
      </div>

      <p className="mt-4 rounded-2xl bg-frost-50 p-3 text-xs leading-relaxed text-frost-700">
        <span className="font-semibold">Why A first?</span> Same category, covers 75% of the request on its own, and
        it is the closest pickup.
      </p>

      <p className="mt-4 flex items-center gap-2 border-t border-cream-300/70 pt-4 text-xs font-medium text-charcoal-700">
        <ShieldCheck className="size-4 text-emerald-700" aria-hidden="true" />
        Awaiting admin approval - AI never allocates on its own
      </p>
    </div>
  )
}

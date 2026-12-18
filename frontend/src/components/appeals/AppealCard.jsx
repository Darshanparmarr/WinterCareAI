import { MessageCircle, Users } from 'lucide-react'
import { appealShareText, whatsAppLink } from '../../utils/appeals'
import { cn } from '../../utils/cn'
import { formatTemp } from '../../utils/coldwave'
import Button from '../ui/Button'
import Card from '../ui/Card'
import ColdWaveBadge from '../weather/ColdWaveBadge'

// Left edge in the cold-wave colour code (the badge repeats it with an icon and a label).
const EDGE = {
  severe_cold_wave: 'border-l-red-600',
  cold_wave: 'border-l-orange-500',
  watch: 'border-l-amber-400',
}

/** How much of the city's open need current stock covers: a two-part bar with a text label. */
function CoverageBar({ covered, needed }) {
  const share = needed > 0 ? (covered / needed) * 100 : 0
  return (
    <div className="mt-3">
      <div className="flex h-2 gap-0.5 overflow-hidden rounded-full" aria-hidden="true">
        {covered > 0 && <span className="rounded-full bg-amber-400" style={{ width: `${share}%` }} />}
        <span className="flex-1 rounded-full bg-cream-300" />
      </div>
      <p className="mt-1.5 text-xs text-charcoal-500">
        Stock covers <span className="font-semibold text-charcoal-700 tabular-nums">{covered}</span> of{' '}
        <span className="tabular-nums">{needed}</span> items needed
      </p>
    </div>
  )
}

/**
 * One city's warmth appeal from the cold-wave watch: the cold coming, what is still missing,
 * and the appeal in English and Hindi. `action` is an optional call to action (donors). Anyone
 * can forward the appeal on WhatsApp; `demo` marks the forwarded text as a demo forecast.
 */
export default function AppealCard({ appeal, action, demo = false, className }) {
  const outlook = {
    level: appeal.level,
    spell: { start: appeal.starts, end: appeal.ends },
    summary: appeal.message_en,
  }
  return (
    <Card as="li" className={cn('flex flex-col border-l-4 p-5', EDGE[appeal.level], className)}>
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-xs font-semibold tracking-wide text-charcoal-500 uppercase">
            Appeal {appeal.rank} · {appeal.state}
          </p>
          <h3 className="mt-0.5 font-display text-xl font-semibold text-charcoal-900">{appeal.city}</h3>
        </div>
        <p className="shrink-0 text-right whitespace-nowrap">
          <span className="block font-display text-lg font-semibold text-charcoal-900 tabular-nums">
            {formatTemp(appeal.coldest_low_c)}
          </span>
          <span className="text-[11px] text-charcoal-500">{appeal.level === 'watch' ? 'low' : 'lowest'}</span>
        </p>
      </div>
      {/* Long spells wrap inside narrow cards instead of running past the edge. */}
      <ColdWaveBadge outlook={outlook} showSource={false} className="mt-2 self-start whitespace-normal!" />

      <p className="mt-4 flex items-baseline gap-2">
        <span className="font-display text-3xl font-semibold text-charcoal-900 tabular-nums">{appeal.short_total}</span>
        <span className="text-sm text-charcoal-600">items still missing</span>
      </p>
      <ul className="mt-2 flex flex-wrap gap-1.5" aria-label="Still missing">
        {appeal.items.map((item) => (
          <li
            key={item.category}
            className="inline-flex items-center gap-1 rounded-lg bg-cream-200/70 px-2 py-1 text-xs text-charcoal-700"
          >
            <span className="font-semibold text-charcoal-900 tabular-nums">{item.short} ×</span>
            {item.label}
          </li>
        ))}
      </ul>
      <CoverageBar covered={appeal.needed_total - appeal.short_total} needed={appeal.needed_total} />
      {appeal.people > 0 && (
        <p className="mt-2 flex items-center gap-1.5 text-xs text-charcoal-500">
          <Users className="size-3.5" aria-hidden="true" />
          {appeal.people} people waiting, in {appeal.requests} {appeal.requests === 1 ? 'request' : 'requests'}
        </p>
      )}

      <div className="mt-4 space-y-2 border-t border-cream-300/80 pt-4 text-sm leading-relaxed">
        <p className="text-charcoal-700">{appeal.message_en}</p>
        <p lang="hi" className="text-charcoal-600">
          {appeal.message_hi}
        </p>
      </div>
      <div className="mt-auto flex flex-col gap-2 pt-5">
        {action}
        <Button
          href={whatsAppLink(appealShareText(appeal, { demo }))}
          target="_blank"
          rel="noopener noreferrer"
          variant="ghost"
          size="sm"
          className="w-full"
          aria-label={`Share the ${appeal.city} appeal on WhatsApp (opens in a new tab)`}
        >
          <MessageCircle className="size-4 text-emerald-700" aria-hidden="true" />
          Share on WhatsApp
        </Button>
      </div>
    </Card>
  )
}

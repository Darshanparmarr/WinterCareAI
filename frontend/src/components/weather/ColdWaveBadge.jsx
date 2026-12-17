import { cn } from '../../utils/cn'
import { COLD_WAVE_LEVELS, formatSpell } from '../../utils/coldwave'

/**
 * "Severe cold wave · Sun, 20 Dec – Wed, 23 Dec" pill. `outlook` is a city's cold-wave
 * outlook: the `cold_outlook` stored with a request's AI priority, or a radar row.
 * Nothing is shown when there is no cold wave or watch. Demo data says so unless
 * `showSource` is off (where the source is already shown nearby).
 */
export default function ColdWaveBadge({ outlook, showDates = true, showSource = true, className }) {
  const meta = COLD_WAVE_LEVELS[outlook?.level]
  if (!meta?.icon) return null
  const Icon = meta.icon
  const demo = showSource && outlook.source === 'demo'
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium whitespace-nowrap ring-1 ring-inset',
        meta.badge,
        className,
      )}
      title={outlook.summary}
    >
      <Icon className="size-3.5" aria-hidden="true" />
      <span>
        {meta.label}
        {showDates && outlook.spell && <span className="font-normal"> · {formatSpell(outlook.spell)}</span>}
        {demo && <span className="font-normal opacity-75"> · demo</span>}
      </span>
    </span>
  )
}

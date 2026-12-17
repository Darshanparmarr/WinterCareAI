import { Eye, Snowflake, ThermometerSnowflake } from 'lucide-react'

/**
 * Cold-wave levels, least to most severe, with IMD-style colour codes (yellow watch, orange
 * cold wave, red severe). Colour never stands alone: badges carry an icon and a label.
 */
export const COLD_WAVE_LEVELS = {
  normal: { label: 'No cold wave', rank: 0 },
  watch: {
    label: 'Cold-wave watch',
    rank: 1,
    icon: Eye,
    badge: 'bg-amber-50 text-amber-900 ring-amber-300',
  },
  cold_wave: {
    label: 'Cold wave',
    rank: 2,
    icon: Snowflake,
    badge: 'bg-orange-50 text-orange-900 ring-orange-300',
    cell: 'bg-orange-400 text-charcoal-900',
  },
  severe_cold_wave: {
    label: 'Severe cold wave',
    rank: 3,
    icon: ThermometerSnowflake,
    badge: 'bg-red-50 text-red-800 ring-red-300',
    cell: 'bg-red-700 text-white',
  },
}

/** Marker fill on the Warmth Map, by cold-wave level (same IMD-style codes as the badges). */
export const LEVEL_FILL = {
  normal: '#8aa6bf', // frost-400
  watch: '#fbbf24', // amber-400
  cold_wave: '#f97316', // orange-500
  severe_cold_wave: '#dc2626', // red-600
}

/** Per-night cell colour: a single night is either normal, cold wave or severe by IMD's criteria. */
export function nightCellClass(level) {
  return COLD_WAVE_LEVELS[level]?.cell ?? 'bg-cream-200/70 text-charcoal-700'
}

/** -1.62 -> "−1.6 °C" (typographic minus). */
export function formatTemp(value, { unit = true } = {}) {
  const text = `${Math.round(value * 10) / 10}`.replace('-', '−')
  return unit ? `${text} °C` : text
}

/** "2026-12-20" -> a local Date (not UTC midnight, which shifts the day west of Greenwich). */
function parseDay(iso) {
  const [year, month, day] = iso.split('-').map(Number)
  return new Date(year, month - 1, day)
}

const weekday = new Intl.DateTimeFormat('en-IN', { weekday: 'short' })
const dayMonth = new Intl.DateTimeFormat('en-IN', { weekday: 'short', day: 'numeric', month: 'short' })

/** "2026-12-20" -> { weekday: "Sun", day: 20 } for table headers. */
export function nightParts(iso) {
  const date = parseDay(iso)
  return { weekday: weekday.format(date), day: date.getDate() }
}

/** "2026-12-20" -> "Sun, 20 Dec" */
export function formatNight(iso) {
  return dayMonth.format(parseDay(iso))
}

/** A spell's dates: "Sun, 20 Dec" or "Sun, 20 Dec – Wed, 23 Dec". */
export function formatSpell(spell) {
  if (!spell) return ''
  return spell.start === spell.end ? formatNight(spell.start) : `${formatNight(spell.start)} – ${formatNight(spell.end)}`
}

export function isAlert(level) {
  return (COLD_WAVE_LEVELS[level]?.rank ?? 0) > 0
}

import { cn } from '../../utils/cn'

const tones = {
  amber: 'bg-amber-100 text-amber-900 ring-amber-200',
  orange: 'bg-orange-100 text-orange-900 ring-orange-200',
  green: 'bg-emerald-50 text-emerald-800 ring-emerald-200',
  frost: 'bg-frost-100 text-frost-700 ring-frost-200',
  red: 'bg-red-50 text-red-800 ring-red-200',
  neutral: 'bg-cream-200 text-charcoal-700 ring-cream-300',
  dark: 'bg-white/10 text-cream-100 ring-white/15',
}

/** Small status/label pill. Tones: amber | orange | green | frost | red | neutral | dark. */
export default function Badge({ tone = 'neutral', className, children }) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset',
        tones[tone],
        className,
      )}
    >
      {children}
    </span>
  )
}

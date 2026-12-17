import { Snowflake } from 'lucide-react'
import { Link } from 'react-router'
import { cn } from '../../utils/cn'

/** WinterCare wordmark. `tone="light"` for dark backgrounds. */
export default function Logo({ to = '/', tone = 'dark', className }) {
  return (
    <Link
      to={to}
      className={cn(
        'inline-flex items-center gap-2.5 rounded-lg focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-orange-700',
        className,
      )}
      aria-label="WinterCare AI home"
    >
      <span className="grid size-9 place-items-center rounded-xl bg-linear-to-br from-amber-400 to-orange-600 text-white shadow-sm">
        <Snowflake className="size-5" strokeWidth={2.25} aria-hidden="true" />
      </span>
      <span
        className={cn(
          'font-display text-xl font-semibold tracking-tight',
          tone === 'light' ? 'text-cream-50' : 'text-charcoal-900',
        )}
      >
        WinterCare <span className={tone === 'light' ? 'text-amber-400' : 'text-orange-700'}>AI</span>
      </span>
    </Link>
  )
}

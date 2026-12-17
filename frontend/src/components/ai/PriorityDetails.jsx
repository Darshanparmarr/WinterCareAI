import { ChevronDown, Info } from 'lucide-react'
import { cn } from '../../utils/cn'
import FactorBars from './FactorBars'

/**
 * Expandable "Why this priority?" panel: the AI summary, each weighted factor and the
 * caveats. `priority` is the analysis object stored on the request.
 */
export default function PriorityDetails({ priority, defaultOpen = false, className }) {
  if (!priority) return null
  return (
    <details className={cn('group rounded-xl bg-cream-100/80 ring-1 ring-cream-300/60 ring-inset', className)} open={defaultOpen}>
      <summary className="flex cursor-pointer list-none items-center justify-between gap-3 px-4 py-2.5 text-sm font-medium text-charcoal-800 [&::-webkit-details-marker]:hidden">
        <span>Why this priority?</span>
        <ChevronDown className="size-4 text-charcoal-500 transition-transform group-open:rotate-180" aria-hidden="true" />
      </summary>
      <div className="space-y-4 px-4 pb-4">
        <p className="text-sm text-charcoal-700">{priority.summary}</p>
        <FactorBars factors={priority.factors} />
        <ul className="space-y-1.5 border-t border-cream-300/70 pt-3">
          {priority.caveats.map((caveat) => (
            <li key={caveat} className="flex gap-2 text-xs leading-relaxed text-charcoal-500">
              <Info className="mt-0.5 size-3.5 shrink-0" aria-hidden="true" />
              {caveat}
            </li>
          ))}
        </ul>
      </div>
    </details>
  )
}

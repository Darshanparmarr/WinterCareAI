import { CircleCheck, CircleQuestionMark, Info, ScanSearch, TriangleExclamationPoint } from 'lucide-react'
import { cn } from '../../utils/cn'

const STATUS = {
  consistent: { icon: CircleCheck, label: 'AI check: matches', classes: 'text-emerald-800' },
  review: { icon: TriangleExclamationPoint, label: 'AI check: review', classes: 'text-amber-900' },
  unclear: { icon: CircleQuestionMark, label: 'AI check: unclear', classes: 'text-charcoal-500' },
  parsed: { icon: ScanSearch, label: 'AI parsed', classes: 'text-frost-700' },
}

const LEVEL_ICON = {
  ok: { icon: CircleCheck, classes: 'text-emerald-700' },
  info: { icon: Info, classes: 'text-frost-700' },
  warning: { icon: TriangleExclamationPoint, classes: 'text-amber-700' },
}

/**
 * Result of the AI donation classifier, shown to the reviewing admin: a one-line verdict
 * that expands into each check (description vs listed items) and any damage warnings.
 */
export default function ClassificationCheck({ classification, className }) {
  if (!classification) return null
  const status = STATUS[classification.status] ?? STATUS.unclear
  const StatusIcon = status.icon
  const confidence = Math.round(classification.confidence * 100)
  return (
    <details className={cn('group text-xs', className)}>
      <summary className={cn('inline-flex cursor-pointer list-none items-center gap-1.5 font-medium [&::-webkit-details-marker]:hidden', status.classes)}>
        <StatusIcon className="size-3.5" aria-hidden="true" />
        {status.label}
        <span className="font-normal text-charcoal-500">· {confidence}% agreement</span>
        <span className="font-normal text-charcoal-400 underline decoration-dotted underline-offset-2 group-open:hidden">details</span>
      </summary>
      <div className="mt-2 max-w-sm space-y-1.5 rounded-lg bg-cream-100 p-3">
        <p className="font-medium text-charcoal-800">{classification.summary}</p>
        {[...classification.warnings.map((message) => ({ level: 'warning', message })), ...classification.checks].map(
          ({ level, message }) => {
            const { icon: Icon, classes } = LEVEL_ICON[level] ?? LEVEL_ICON.info
            return (
              <p key={message} className="flex gap-1.5 leading-relaxed text-charcoal-700">
                <Icon className={cn('mt-0.5 size-3.5 shrink-0', classes)} aria-hidden="true" />
                {message}
              </p>
            )
          },
        )}
        <p className="pt-1 text-[11px] text-charcoal-400">Rule-based check ({classification.engine}). Agreement is a heuristic, not a probability.</p>
      </div>
    </details>
  )
}

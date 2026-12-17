import { CircleCheck, CircleX, Info, TriangleExclamationPoint, X } from 'lucide-react'
import { cn } from '../../utils/cn'

const TONES = {
  info: { icon: Info, classes: 'bg-frost-50 text-frost-700 ring-frost-200' },
  success: { icon: CircleCheck, classes: 'bg-emerald-50 text-emerald-800 ring-emerald-200' },
  warning: { icon: TriangleExclamationPoint, classes: 'bg-amber-50 text-amber-900 ring-amber-200' },
  error: { icon: CircleX, classes: 'bg-red-50 text-red-800 ring-red-200' },
}

/** Inline message. Errors are announced immediately to screen readers. */
export default function Alert({ tone = 'info', title, children, onDismiss, className }) {
  const { icon: Icon, classes } = TONES[tone]
  return (
    <div
      role={tone === 'error' ? 'alert' : 'status'}
      className={cn('flex gap-3 rounded-xl px-4 py-3 text-sm ring-1 ring-inset', classes, className)}
    >
      <Icon className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
      <div className="flex-1">
        {title && <p className="font-semibold">{title}</p>}
        {children && <div className={cn(title && 'mt-0.5')}>{children}</div>}
      </div>
      {onDismiss && (
        <button type="button" onClick={onDismiss} className="-m-1 rounded p-1 opacity-70 hover:opacity-100" aria-label="Dismiss">
          <X className="size-4" />
        </button>
      )}
    </div>
  )
}

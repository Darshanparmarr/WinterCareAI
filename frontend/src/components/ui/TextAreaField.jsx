import { useId } from 'react'
import { cn } from '../../utils/cn'

/** Labelled multi-line text input with hint/error. */
export default function TextAreaField({ label, error, hint, className, id, rows = 3, ...textareaProps }) {
  const generatedId = useId()
  const fieldId = id ?? generatedId
  const messageId = `${fieldId}-message`
  const message = error || hint

  return (
    <div className={className}>
      <label htmlFor={fieldId} className="mb-1.5 block text-sm font-medium text-charcoal-800">
        {label}
      </label>
      <textarea
        id={fieldId}
        rows={rows}
        aria-invalid={error ? true : undefined}
        aria-describedby={message ? messageId : undefined}
        className={cn(
          'w-full rounded-xl border bg-white px-3.5 py-2.5 text-sm text-charcoal-900 transition',
          'placeholder:text-charcoal-400 focus:ring-4 focus:outline-none',
          error
            ? 'border-red-400 focus:border-red-500 focus:ring-red-100'
            : 'border-cream-300 focus:border-orange-600 focus:ring-orange-100',
        )}
        {...textareaProps}
      />
      {message && (
        <p id={messageId} className={cn('mt-1.5 text-xs', error ? 'text-red-700' : 'text-charcoal-500')}>
          {message}
        </p>
      )}
    </div>
  )
}

import { useId } from 'react'
import { cn } from '../../utils/cn'

/**
 * Labelled text input with optional leading icon, hint and error message.
 * Any extra props (type, name, value, onChange, autoComplete...) go to the <input>.
 */
export default function TextField({ label, error, hint, icon: Icon, className, id, ...inputProps }) {
  const generatedId = useId()
  const inputId = id ?? generatedId
  const messageId = `${inputId}-message`
  const message = error || hint

  return (
    <div className={className}>
      <label htmlFor={inputId} className="mb-1.5 block text-sm font-medium text-charcoal-800">
        {label}
      </label>
      <div className="relative">
        {Icon && (
          <Icon
            className="pointer-events-none absolute top-1/2 left-3.5 size-4 -translate-y-1/2 text-charcoal-400"
            aria-hidden="true"
          />
        )}
        <input
          id={inputId}
          aria-invalid={error ? true : undefined}
          aria-describedby={message ? messageId : undefined}
          className={cn(
            'h-11 w-full rounded-xl border bg-white px-3.5 text-sm text-charcoal-900 transition',
            'placeholder:text-charcoal-400 focus:ring-4 focus:outline-none',
            Icon && 'pl-10',
            error
              ? 'border-red-400 focus:border-red-500 focus:ring-red-100'
              : 'border-cream-300 focus:border-orange-600 focus:ring-orange-100',
          )}
          {...inputProps}
        />
      </div>
      {message && (
        <p id={messageId} className={cn('mt-1.5 text-xs', error ? 'text-red-700' : 'text-charcoal-500')}>
          {message}
        </p>
      )}
    </div>
  )
}

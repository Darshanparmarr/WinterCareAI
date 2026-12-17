import { ChevronDown } from 'lucide-react'
import { useId } from 'react'
import { cn } from '../../utils/cn'

/**
 * Labelled <select>. `options` is [{ value, label }]. Set `hideLabel` for compact rows
 * (the label is still read by screen readers).
 */
export default function SelectField({
  label,
  options = [],
  placeholder,
  error,
  hint,
  hideLabel = false,
  className,
  id,
  ...selectProps
}) {
  const generatedId = useId()
  const selectId = id ?? generatedId
  const messageId = `${selectId}-message`
  const message = error || hint

  return (
    <div className={className}>
      <label
        htmlFor={selectId}
        className={cn('mb-1.5 block text-sm font-medium text-charcoal-800', hideLabel && 'sr-only')}
      >
        {label}
      </label>
      <div className="relative">
        <select
          id={selectId}
          aria-invalid={error ? true : undefined}
          aria-describedby={message ? messageId : undefined}
          className={cn(
            'h-11 w-full appearance-none rounded-xl border bg-white pr-9 pl-3.5 text-sm text-charcoal-900 transition',
            'focus:ring-4 focus:outline-none',
            error
              ? 'border-red-400 focus:border-red-500 focus:ring-red-100'
              : 'border-cream-300 focus:border-orange-600 focus:ring-orange-100',
          )}
          {...selectProps}
        >
          {placeholder !== undefined && (
            <option value="" disabled>
              {placeholder}
            </option>
          )}
          {options.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
        <ChevronDown
          className="pointer-events-none absolute top-1/2 right-3 size-4 -translate-y-1/2 text-charcoal-400"
          aria-hidden="true"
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

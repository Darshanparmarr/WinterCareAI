import { cn } from '../../utils/cn'

/** Scrollable, bordered table container. Use with Th / Td below. */
export function Table({ caption, children, className }) {
  return (
    <div className={cn('overflow-x-auto rounded-2xl border border-cream-300/70 bg-cream-50', className)}>
      <table className="min-w-full text-left text-sm">
        {caption && <caption className="sr-only">{caption}</caption>}
        {children}
      </table>
    </div>
  )
}

export function Th({ className, children, ...props }) {
  return (
    <th
      scope="col"
      className={cn(
        'border-b border-cream-300/70 bg-cream-100 px-4 py-3 text-xs font-semibold tracking-wide whitespace-nowrap text-charcoal-500 uppercase',
        className,
      )}
      {...props}
    >
      {children}
    </th>
  )
}

export function Td({ className, children, ...props }) {
  return (
    <td className={cn('border-b border-cream-200 px-4 py-3.5 align-top text-charcoal-700', className)} {...props}>
      {children}
    </td>
  )
}

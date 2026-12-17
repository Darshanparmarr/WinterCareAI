import { cn } from '../../utils/cn'

/** Surface container used across the app. Pass `as="section"` etc. to change the element. */
export default function Card({ as: Element = 'div', className, children, ...props }) {
  return (
    <Element
      className={cn(
        'rounded-2xl border border-cream-300/70 bg-cream-50 shadow-[0_1px_2px_rgba(28,31,36,0.04)]',
        className,
      )}
      {...props}
    >
      {children}
    </Element>
  )
}

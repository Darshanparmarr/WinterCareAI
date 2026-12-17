import { cn } from '../../utils/cn'

/** Eyebrow + title + description block used at the top of page sections. */
export default function SectionHeading({ eyebrow, title, description, align = 'left', tone = 'dark', className }) {
  const light = tone === 'light'

  return (
    <div className={cn('max-w-2xl', align === 'center' && 'mx-auto text-center', className)}>
      {eyebrow && (
        <p className={cn('text-sm font-semibold tracking-wide uppercase', light ? 'text-amber-400' : 'text-orange-700')}>
          {eyebrow}
        </p>
      )}
      <h2
        className={cn(
          'mt-2 font-display text-3xl font-semibold tracking-tight sm:text-4xl',
          light ? 'text-cream-50' : 'text-charcoal-900',
        )}
      >
        {title}
      </h2>
      {description && (
        <p className={cn('mt-4 text-base leading-relaxed sm:text-lg', light ? 'text-cream-200/80' : 'text-charcoal-500')}>
          {description}
        </p>
      )}
    </div>
  )
}

import { Link } from 'react-router'
import { cn } from '../../utils/cn'

const base =
  'inline-flex items-center justify-center gap-2 rounded-xl font-medium whitespace-nowrap transition-colors ' +
  'focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-orange-700 ' +
  'disabled:pointer-events-none disabled:opacity-60'

const variants = {
  primary: 'bg-orange-700 text-white shadow-sm hover:bg-orange-800',
  dark: 'bg-charcoal-900 text-cream-50 shadow-sm hover:bg-charcoal-800',
  secondary: 'bg-white text-charcoal-900 ring-1 ring-cream-300 ring-inset hover:bg-cream-50',
  ghost: 'text-charcoal-700 hover:bg-cream-200 hover:text-charcoal-900',
  light: 'bg-cream-50 text-charcoal-900 shadow-sm hover:bg-white',
}

const sizes = {
  sm: 'h-9 px-3.5 text-sm',
  md: 'h-11 px-5 text-sm',
  lg: 'h-12 px-6 text-base',
}

/**
 * Button that renders a router <Link> when `to` is given, a plain <a> for an external `href`,
 * otherwise a <button>. Variants: primary | dark | secondary | ghost | light. Sizes: sm | md | lg.
 */
export default function Button({
  to,
  href,
  variant = 'primary',
  size = 'md',
  type = 'button',
  className,
  children,
  ...props
}) {
  const classes = cn(base, variants[variant], sizes[size], className)

  if (to) {
    return (
      <Link to={to} className={classes} {...props}>
        {children}
      </Link>
    )
  }

  if (href) {
    return (
      <a href={href} className={classes} {...props}>
        {children}
      </a>
    )
  }

  return (
    <button type={type} className={classes} {...props}>
      {children}
    </button>
  )
}

/** Join CSS class names, skipping falsy values: cn('a', isActive && 'b'). */
export function cn(...classes) {
  return classes.filter(Boolean).join(' ')
}

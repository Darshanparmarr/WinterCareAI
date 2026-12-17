// Client-side validation helpers. The backend re-validates everything (Phase 3).

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

export function isValidEmail(value) {
  return EMAIL_PATTERN.test(value.trim())
}

export const PASSWORD_HINT = 'At least 8 characters, including a letter and a number.'

/** Returns an error message for a weak password, or '' if it is acceptable. */
export function passwordError(value) {
  if (value.length < 8) return 'Use at least 8 characters.'
  if (!/[A-Za-z]/.test(value) || !/\d/.test(value)) return 'Include at least one letter and one number.'
  return ''
}

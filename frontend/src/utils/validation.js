// Client-side validation helpers. The backend re-validates everything (Phase 3).

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

export function isValidEmail(value) {
  return EMAIL_PATTERN.test(value.trim())
}

export const PASSWORD_HINT = 'At least 8 characters, including a letter and a number.'

/**
 * Validate item lines from ItemLinesEditor. Returns an error message or ''.
 * Mirrors the backend rules (which re-check everything).
 */
export function itemLinesError(lines, { withCondition, maxQuantity }) {
  if (lines.length === 0) return 'Add at least one item.'
  for (const line of lines) {
    if (!line.category) return 'Choose an item type for every line.'
    if (withCondition && !line.condition) return 'Choose a condition for every line.'
    const quantity = Number(line.quantity)
    if (!Number.isInteger(quantity) || quantity < 1 || quantity > maxQuantity) {
      return `Quantities must be whole numbers from 1 to ${maxQuantity}.`
    }
  }
  const keys = lines.map((line) => (withCondition ? `${line.category}|${line.condition}` : line.category))
  if (new Set(keys).size !== keys.length) {
    return withCondition
      ? 'Each item type and condition can appear only once - combine the quantities.'
      : 'Each item type can appear only once - combine the quantities.'
  }
  return ''
}

/** Returns an error message for a weak password, or '' if it is acceptable. */
export function passwordError(value) {
  if (value.length < 8) return 'Use at least 8 characters.'
  if (!/[A-Za-z]/.test(value) || !/\d/.test(value)) return 'Include at least one letter and one number.'
  return ''
}

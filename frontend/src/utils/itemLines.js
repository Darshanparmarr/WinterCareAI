// Helpers for the editable item lines used by donation and request forms.

export const MAX_LINES = 10

let nextKey = 1

/** A blank line; `key` keeps React rows stable while lines are added/removed. */
export function newLine() {
  return { key: nextKey++, category: '', condition: '', quantity: '' }
}

/** Convert editor lines to the API payload shape. */
export function linesToPayload(lines, { withCondition }) {
  return lines.map((line) => ({
    category: line.category,
    ...(withCondition && { condition: line.condition }),
    quantity: Number(line.quantity),
  }))
}

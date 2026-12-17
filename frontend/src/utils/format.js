const dateFormatter = new Intl.DateTimeFormat('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })
const dateTimeFormatter = new Intl.DateTimeFormat('en-IN', {
  day: 'numeric',
  month: 'short',
  hour: 'numeric',
  minute: '2-digit',
})

export function formatDate(iso) {
  return iso ? dateFormatter.format(new Date(iso)) : '-'
}

export function formatDateTime(iso) {
  return iso ? dateTimeFormatter.format(new Date(iso)) : '-'
}

/** "PARTIALLY_FULFILLED" -> "Partially fulfilled" */
export function statusLabel(status) {
  const text = status.replaceAll('_', ' ').toLowerCase()
  return text.charAt(0).toUpperCase() + text.slice(1)
}

export function formatNumber(value) {
  return new Intl.NumberFormat('en-IN').format(value)
}

/** 4.04 -> "4.0 km"; 0.2 -> "under 1 km" */
export function formatKm(km) {
  return km < 1 ? 'under 1 km' : `${km.toFixed(1)} km`
}

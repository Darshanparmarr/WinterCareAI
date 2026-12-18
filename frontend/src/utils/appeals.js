// Helpers for warmth appeals from the cold-wave watch.

/** How the newest watch ran: "nightly schedule · AWS Lambda (SAM local)". */
export function runLabel(run) {
  const where = run.runtime === 'aws-lambda' ? 'AWS Lambda (SAM local)' : 'built-in engine'
  if (run.trigger === 'schedule') return `nightly schedule · ${where}`
  if (run.trigger === 'admin') return `run by an administrator · ${where}`
  return `demo seed · ${where}`
}

/**
 * The appeal as a message to forward: the English and Hindi text the watch wrote, and a link
 * back to WinterCare to sign up as a donor. A demo forecast says so, in both languages, so a
 * forwarded message never passes an invented cold wave off as real. City-level only.
 */
export function appealShareText(appeal, { demo = false, origin = window.location.origin } = {}) {
  const parts = [`*WinterCare warmth appeal: ${appeal.city}*`, appeal.message_en, appeal.message_hi]
  if (demo) parts.push('(Demo scenario: this forecast is invented. / डेमो: यह पूर्वानुमान काल्पनिक है।)')
  parts.push(`Donate warmth / गर्म कपड़े दान करें: ${origin}/register?role=donor`)
  return parts.join('\n\n')
}

/** A wa.me link that opens WhatsApp with the text ready to send to any chat. No API, no key. */
export function whatsAppLink(text) {
  return `https://wa.me/?text=${encodeURIComponent(text)}`
}

/** The appeal a donor answers, passed to the donation form through router state. */
export function appealState(appeal) {
  return {
    appeal: {
      city: appeal.city,
      level: appeal.level,
      items: appeal.items.map(({ category, label, short }) => ({ category, label, short })),
    },
  }
}

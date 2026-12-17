// Helpers for warmth appeals from the cold-wave watch.

/** How the newest watch ran: "nightly schedule · AWS Lambda (SAM local)". */
export function runLabel(run) {
  const where = run.runtime === 'aws-lambda' ? 'AWS Lambda (SAM local)' : 'built-in engine'
  if (run.trigger === 'schedule') return `nightly schedule · ${where}`
  if (run.trigger === 'admin') return `run by an administrator · ${where}`
  return `demo seed · ${where}`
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

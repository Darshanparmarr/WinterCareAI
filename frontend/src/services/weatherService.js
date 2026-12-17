import api from './api'

const FRESH_MS = 5 * 60 * 1000
let cached = null // { at, promise }

/**
 * Cold-Wave Radar: every city's night-time low forecast read with IMD's cold-wave criteria.
 * Public endpoint. The app-shell ticker and the dashboard share one request every 5 minutes.
 */
export function getColdOutlook() {
  if (cached && Date.now() - cached.at < FRESH_MS) return cached.promise
  const promise = api.get('/weather/cold-outlook').then(({ data }) => data)
  cached = { at: Date.now(), promise }
  promise.catch(() => {
    if (cached?.promise === promise) cached = null // retry on the next call
  })
  return promise
}

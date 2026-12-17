import api from './api'

/** City totals and flows of approved allocations, with cold-wave levels. Public (landing page). */
export async function getPublicWarmthMap() {
  const { data } = await api.get('/public/warmth-map')
  return data
}

/** Admins: the public map plus AI-proposed flows and, with colderBy > 0, a what-if cold snap. */
export async function getWarmthMap(colderBy = 0) {
  const { data } = await api.get('/warmth-map', { params: colderBy ? { colder_by: colderBy } : {} })
  return data
}

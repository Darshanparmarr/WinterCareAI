import api from './api'

/** Admins: open requests ranked by AI priority. Organizations: their own requests. */
export async function getMatchingOverview() {
  const { data } = await api.get('/matching')
  return data
}

export async function runMatching() {
  const { data } = await api.post('/matching/run')
  return data
}

export async function approveRecommendation(id) {
  const { data } = await api.post(`/matching/recommendations/${id}/approve`)
  return data
}

export async function rejectRecommendation(id) {
  const { data } = await api.post(`/matching/recommendations/${id}/reject`)
  return data
}

/** Approve every pending recommendation for one request (all or nothing). */
export async function approveAllForRequest(requestId) {
  const { data } = await api.post(`/matching/requests/${requestId}/approve`)
  return data
}

/** Admins: where the AI engine runs (built-in or the AWS Lambda run by SAM) and whether it answers. */
export async function getEngineStatus() {
  const { data } = await api.get('/ai/engine')
  return data
}

/** Structure a free-text donation description (nothing is stored). */
export async function classifyDescription(description) {
  const { data } = await api.post('/ai/classify', { description })
  return data
}

/** Bol ke bataiye: draft a relief request from text said or typed in Hindi, Hinglish or English (nothing is stored). */
export async function parseRequestText(text) {
  const { data } = await api.post('/ai/parse-request', { text })
  return data
}

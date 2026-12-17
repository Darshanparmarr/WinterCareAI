import api from './api'

export async function listRequests(status) {
  const { data } = await api.get('/requests', { params: status ? { status } : {} })
  return data
}

export async function createRequest({ title, description, city, urgency, peopleAffected, items }) {
  const { data } = await api.post('/requests', {
    title,
    description,
    city: city || null,
    urgency,
    people_affected: peopleAffected ? Number(peopleAffected) : null,
    items,
  })
  return data
}

export async function startReview(id) {
  const { data } = await api.post(`/requests/${id}/review`)
  return data
}

export async function approveRequest(id) {
  const { data } = await api.post(`/requests/${id}/approve`)
  return data
}

export async function rejectRequest(id, reason) {
  const { data } = await api.post(`/requests/${id}/reject`, { reason })
  return data
}

export async function cancelRequest(id) {
  const { data } = await api.post(`/requests/${id}/cancel`)
  return data
}

import api from './api'

export async function listDistributions(status) {
  const { data } = await api.get('/distributions', { params: status ? { status } : {} })
  return data
}

export async function listVolunteers() {
  const { data } = await api.get('/distributions/volunteers')
  return data
}

export async function assignVolunteer(distributionId, volunteerId) {
  const { data } = await api.post(`/distributions/${distributionId}/assign`, { volunteer_id: Number(volunteerId) })
  return data
}

export async function cancelDistribution(distributionId) {
  const { data } = await api.post(`/distributions/${distributionId}/cancel`)
  return data
}

// --- Volunteer tasks ---

export async function listTasks() {
  const { data } = await api.get('/tasks')
  return data
}

export async function acceptTask(id) {
  const { data } = await api.post(`/tasks/${id}/accept`)
  return data
}

export async function declineTask(id, reason) {
  const { data } = await api.post(`/tasks/${id}/decline`, { reason })
  return data
}

export async function pickupTask(id) {
  const { data } = await api.post(`/tasks/${id}/pickup`)
  return data
}

export async function deliverTask(id) {
  const { data } = await api.post(`/tasks/${id}/deliver`)
  return data
}

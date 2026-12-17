import api from './api'

export async function listDonations(status) {
  const { data } = await api.get('/donations', { params: status ? { status } : {} })
  return data
}

export async function createDonation({ description, pickupCity, items }) {
  const { data } = await api.post('/donations', { description, pickup_city: pickupCity, items })
  return data
}

export async function approveDonation(id) {
  const { data } = await api.post(`/donations/${id}/approve`)
  return data
}

export async function rejectDonation(id, reason) {
  const { data } = await api.post(`/donations/${id}/reject`, { reason })
  return data
}

export async function cancelDonation(id) {
  const { data } = await api.post(`/donations/${id}/cancel`)
  return data
}

/** Donor Warmth Journey: where each part of the donation went, why, and every step so far. */
export async function getDonationJourney(id) {
  const { data } = await api.get(`/donations/${id}/journey`)
  return data
}

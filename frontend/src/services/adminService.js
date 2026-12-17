import api from './api'

export async function listOrganizations() {
  const { data } = await api.get('/organizations')
  return data
}

export async function verifyOrganization(id) {
  const { data } = await api.post(`/organizations/${id}/verify`)
  return data
}

export async function listUsers() {
  const { data } = await api.get('/users')
  return data
}

export async function setUserActive(id, isActive) {
  const { data } = await api.patch(`/users/${id}/status`, { is_active: isActive })
  return data
}

export async function getInventory() {
  const { data } = await api.get('/inventory')
  return data
}

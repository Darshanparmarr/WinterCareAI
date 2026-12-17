import api from './api'

/** Tonight's warmth appeals from the newest run of the cold-wave watch. Public. */
export async function getPublicAppeals() {
  const { data } = await api.get('/public/appeals')
  return data
}

/** Admins: the newest watch's full report, with how and when it ran. */
export async function getWatchReport() {
  const { data } = await api.get('/appeals/report')
  return data
}

/** Admins: run the cold-wave watch now. It reads and raises appeals; it never allocates. */
export async function runWatch() {
  const { data } = await api.post('/appeals/run')
  return data
}

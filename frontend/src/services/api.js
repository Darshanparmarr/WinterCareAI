import axios from 'axios'
import { SESSION_EXPIRED_EVENT, clearSession, getToken } from './session'

// Single Axios instance shared by the whole app.
// In development the base URL is "/api", which Vite proxies to FastAPI (see vite.config.js).
const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 15000,
})

// Attach the login token to every request.
api.interceptors.request.use((config) => {
  const token = getToken()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// A 401 while signed in means the token expired or the account was disabled:
// clear the session and let AuthProvider send the user to the login page.
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && getToken()) {
      clearSession()
      window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT))
    }
    return Promise.reject(error)
  },
)

export default api

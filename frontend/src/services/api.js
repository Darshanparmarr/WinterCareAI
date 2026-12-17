import axios from 'axios'

// Single Axios instance shared by the whole app.
// In development the base URL is "/api", which Vite proxies to FastAPI (see vite.config.js).
const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 10000,
})

export default api

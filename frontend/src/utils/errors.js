/** Turn an Axios/FastAPI error into a message that can be shown to the user. */
export function getErrorMessage(error, fallback = 'Something went wrong. Please try again.') {
  if (!error?.response) {
    return 'Cannot reach the WinterCare server. Please check that the backend is running.'
  }
  const detail = error.response.data?.detail
  if (typeof detail === 'string') return detail
  // FastAPI validation errors: [{ loc: [...], msg: "Value error, ..." }]
  if (Array.isArray(detail) && detail.length > 0) {
    return String(detail[0].msg ?? fallback).replace(/^Value error, /, '')
  }
  return fallback
}

import { useEffect, useState } from 'react'
import { CircleCheck, CircleX, LoaderCircle, Snowflake } from 'lucide-react'
import api from './services/api'

// Phase 1 placeholder: proves the frontend can reach the FastAPI backend.
// Replaced by the real landing page and router in Phase 2.
function App() {
  const [health, setHealth] = useState({ state: 'loading' })

  useEffect(() => {
    api
      .get('/health')
      .then((res) => setHealth({ state: 'ok', data: res.data }))
      .catch((err) => setHealth({ state: 'error', message: err.message }))
  }, [])

  return (
    <main className="flex min-h-screen items-center justify-center p-6">
      <div className="w-full max-w-md rounded-2xl border border-cream-200 bg-cream-50 p-8 shadow-sm">
        <div className="flex items-center gap-3">
          <span className="rounded-xl bg-amber-100 p-2 text-amber-600">
            <Snowflake className="size-6" aria-hidden="true" />
          </span>
          <div>
            <h1 className="text-xl font-semibold">WinterCare AI</h1>
            <p className="text-sm text-charcoal-500">Development environment check</p>
          </div>
        </div>

        <div className="mt-6 rounded-xl bg-cream-100 p-4 text-sm">
          {health.state === 'loading' && (
            <p className="flex items-center gap-2 text-charcoal-700">
              <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />
              Contacting backend…
            </p>
          )}
          {health.state === 'ok' && (
            <p className="flex items-center gap-2 text-emerald-700">
              <CircleCheck className="size-4" aria-hidden="true" />
              Backend connected: {health.data.service} v{health.data.version}
            </p>
          )}
          {health.state === 'error' && (
            <p className="flex items-center gap-2 text-red-700">
              <CircleX className="size-4" aria-hidden="true" />
              Backend unreachable ({health.message}). Is FastAPI running on port 8000?
            </p>
          )}
        </div>
      </div>
    </main>
  )
}

export default App

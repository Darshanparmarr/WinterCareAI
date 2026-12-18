import { ArrowRight, BellRing, CircleCheck, Clock, HandHeart, Phone, Play } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router'
import { useApiResource } from '../../hooks/useApiResource'
import { getPublicAppeals, getWatchReport, runWatch } from '../../services/appealService'
import { appealState, runLabel } from '../../utils/appeals'
import { getErrorMessage } from '../../utils/errors'
import { formatDateTime } from '../../utils/format'
import Alert from '../ui/Alert'
import Button from '../ui/Button'
import Card from '../ui/Card'
import ColdWaveBadge from '../weather/ColdWaveBadge'
import { SourceTag } from '../weather/ColdWaveTicker'
import AppealCard from './AppealCard'

const SOURCE_LABELS = {
  live: 'Live forecast from Open-Meteo',
  demo: 'Demo scenario, not a real forecast',
}

function forecastTag(source) {
  return source && SOURCE_LABELS[source] ? <SourceTag outlook={{ source, source_label: SOURCE_LABELS[source] }} /> : null
}

/**
 * Cards for tonight's appeals. `actionFor(appeal)` adds a call to action to each;
 * `forecastSource` marks shared appeals as a demo when the forecast is the demo scenario.
 */
export function AppealGrid({ appeals, actionFor, forecastSource }) {
  return (
    <ul className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
      {appeals.map((appeal) => (
        <AppealCard key={appeal.city} appeal={appeal} action={actionFor?.(appeal)} demo={forecastSource === 'demo'} />
      ))}
    </ul>
  )
}

function CityList({ title, icon: Icon, hint, rows, detail }) {
  if (rows.length === 0) return null
  return (
    <div className="rounded-xl bg-cream-100/80 p-4 ring-1 ring-cream-300/70 ring-inset">
      <h3 className="flex items-center gap-1.5 text-sm font-semibold text-charcoal-900">
        <Icon className="size-4 text-charcoal-500" aria-hidden="true" />
        {title}
      </h3>
      <p className="mt-1 text-xs text-charcoal-500">{hint}</p>
      <ul className="mt-3 space-y-2">
        {rows.map((row) => (
          <li key={row.city} className="flex flex-wrap items-center gap-x-2 gap-y-1 text-sm">
            <span className="font-medium text-charcoal-900">{row.city}</span>
            <ColdWaveBadge outlook={{ level: row.level, spell: { start: row.starts, end: row.ends } }} showSource={false} />
            {detail && <span className="text-xs text-charcoal-500">{detail(row)}</span>}
          </li>
        ))}
      </ul>
    </div>
  )
}

/**
 * Tonight's warmth appeals from the cold-wave watch, on the dashboard. Donors get a call to
 * action on each appeal; admins also see the cities stock can cover, the cities at risk with
 * no request, how the watch ran, and can run it now.
 */
export default function AppealsPanel({ isAdmin = false, isDonor = false }) {
  const { data, error, reload } = useApiResource(
    () => (isAdmin ? getWatchReport() : getPublicAppeals()),
    `appeals:${isAdmin ? 'admin' : 'public'}`,
  )
  const [running, setRunning] = useState(false)
  const [runError, setRunError] = useState('')

  async function handleRun() {
    setRunning(true)
    setRunError('')
    try {
      await runWatch()
      reload()
    } catch (err) {
      setRunError(getErrorMessage(err))
    } finally {
      setRunning(false)
    }
  }

  if (!data) {
    if (error) return null // the rest of the dashboard does not depend on it
    return <Card className="h-72 animate-pulse p-6" aria-hidden="true" />
  }
  if (!isAdmin && data.appeals.length === 0) return null // nothing to ask donors for

  const { run } = data
  return (
    <Card as="section" aria-labelledby="appeals-heading" className="p-5 sm:p-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 id="appeals-heading" className="flex items-center gap-2 font-display text-xl font-semibold text-charcoal-900">
            <BellRing className="size-5 text-orange-700" aria-hidden="true" />
            Tonight&rsquo;s warmth appeals
          </h2>
          <p className="mt-1 max-w-2xl text-sm text-charcoal-500">
            Every evening WinterCare&rsquo;s cold-wave watch reads the forecast with IMD&rsquo;s criteria, runs AI matching in
            memory, and asks donors for whatever current stock cannot cover before the cold arrives.
            {isAdmin && ' It never allocates anything.'}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {forecastTag(data.forecast_source)}
          {isAdmin && (
            <Button variant="secondary" size="sm" onClick={handleRun} disabled={running}>
              <Play className="size-4 text-orange-700" aria-hidden="true" />
              {running ? 'Watching…' : 'Run the watch now'}
            </Button>
          )}
        </div>
      </div>

      {run && (
        <p className="mt-3 flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-charcoal-500">
          <Clock className="size-3.5" aria-hidden="true" />
          <span>
            Watch ran {formatDateTime(run.ran_at)} · {runLabel(run)}
            {isAdmin && run.run_by && ` (${run.run_by})`}
          </span>
        </p>
      )}
      {isAdmin && (
        <p className="mt-1 text-xs text-charcoal-500">
          Schedule: {data.schedule.description} EventBridge Scheduler (
          <code className="rounded bg-cream-200 px-1">{data.schedule.expression}</code>, {data.schedule.timezone}) invokes the
          ColdWaveWatchFunction Lambda.
          {!data.schedule.token_configured && ' Set WATCH_TOKEN in backend/.env so it can report back.'}
        </p>
      )}

      {runError && (
        <Alert tone="error" className="mt-4">
          {runError}
        </Alert>
      )}
      {isAdmin && run?.note && (
        <Alert tone="warning" className="mt-4">
          {run.note}
        </Alert>
      )}
      {run?.stale && (
        <Alert tone="warning" className="mt-4">
          This watch is more than a day old. {isAdmin ? 'Run it now for tonight’s appeals.' : 'New appeals will follow.'}
        </Alert>
      )}

      {data.summary && (
        <p className="mt-4 flex items-start gap-2 text-sm font-medium text-charcoal-800">
          {data.appeals.length === 0 && <CircleCheck className="mt-0.5 size-4 shrink-0 text-emerald-700" aria-hidden="true" />}
          {data.summary}
        </p>
      )}
      {!run && <p className="mt-4 text-sm text-charcoal-500">The watch has not run yet.</p>}

      {data.appeals.length > 0 && (
        <div className="mt-5">
          <AppealGrid
            appeals={data.appeals}
            forecastSource={data.forecast_source}
            actionFor={
              isDonor
                ? (appeal) => (
                    <Button to="/app/donations" state={appealState(appeal)} size="sm" className="w-full">
                      <HandHeart className="size-4" aria-hidden="true" />
                      Donate for {appeal.city}
                    </Button>
                  )
                : undefined
            }
          />
        </div>
      )}

      {isAdmin && (data.covered.length > 0 || data.no_requests.length > 0) && (
        <div className="mt-5 grid gap-4 md:grid-cols-2">
          <CityList
            title="Covered by current stock"
            icon={CircleCheck}
            hint="Stock can cover every open need here. Approve the AI matches before the cold arrives."
            rows={data.covered}
            detail={(row) => `${row.needed_total} items needed`}
          />
          <CityList
            title="At risk, with no open request"
            icon={Phone}
            hint="No relief group here has asked for help yet. Worth a call to partners."
            rows={data.no_requests}
          />
          {data.covered.length > 0 && (
            <Link
              to="/app/matching"
              className="inline-flex items-center gap-1.5 self-start rounded text-sm font-semibold text-orange-700 hover:text-orange-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-orange-700"
            >
              Open AI matching
              <ArrowRight className="size-4" aria-hidden="true" />
            </Link>
          )}
        </div>
      )}
    </Card>
  )
}

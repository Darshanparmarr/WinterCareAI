import { Boxes, ClipboardList, Hourglass, PackageCheck, Scale, ShieldCheck, Sparkles } from 'lucide-react'
import { useState } from 'react'
import ConfirmDialog from '../../../components/app/ConfirmDialog'
import Alert from '../../../components/ui/Alert'
import Button from '../../../components/ui/Button'
import Card from '../../../components/ui/Card'
import EmptyState from '../../../components/ui/EmptyState'
import PageHeader from '../../../components/ui/PageHeader'
import StatTile from '../../../components/ui/StatTile'
import { useApiResource } from '../../../hooks/useApiResource'
import {
  approveAllForRequest,
  approveRecommendation,
  getMatchingOverview,
  rejectRecommendation,
  runMatching,
} from '../../../services/matchingService'
import { getErrorMessage } from '../../../utils/errors'
import { formatDateTime } from '../../../utils/format'
import MatchRequestCard from './MatchRequestCard'

const SCORING = [
  { label: 'Quantity fit', max: 30, text: 'How much of the remaining need one donation covers.' },
  { label: 'Proximity', max: 30, text: 'Distance from pickup point to the organization.' },
  { label: 'Item condition', max: 20, text: 'New 20, like new 18, good 15, fair 8.' },
  { label: 'Request urgency', max: 20, text: 'The request’s AI priority score.' },
]

const RULES = [
  'Same item category only.',
  'Never more than a donation holds or a request still needs.',
  'Most urgent requests get first pick of scarce stock.',
  'Thermal wear and socks must be new or like new; heaters at least good.',
  'A pairing you reject is never suggested again.',
]

function StockPanel({ stock }) {
  const max = Math.max(1, ...stock.map((s) => s.available))
  return (
    <Card className="p-5">
      <h2 className="flex items-center gap-2 text-sm font-semibold text-charcoal-900">
        <Boxes className="size-4 text-charcoal-500" aria-hidden="true" />
        Available stock
      </h2>
      {stock.length === 0 ? (
        <p className="mt-3 text-sm text-charcoal-500">No unallocated stock. Approve donations to add some.</p>
      ) : (
        <ul className="mt-4 space-y-3">
          {stock.map((line) => (
            <li key={line.category}>
              <div className="flex justify-between text-sm">
                <span className="text-charcoal-800">{line.label}</span>
                <span className="font-semibold tabular-nums text-charcoal-900">{line.available}</span>
              </div>
              <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-cream-200" aria-hidden="true">
                <div className="h-full rounded-full bg-charcoal-700" style={{ width: `${(line.available / max) * 100}%` }} />
              </div>
              {line.eligible < line.available && (
                <p className="mt-1 text-xs text-amber-800">
                  {line.available - line.eligible} held back by condition rules
                </p>
              )}
            </li>
          ))}
        </ul>
      )}
    </Card>
  )
}

function MethodPanel() {
  return (
    <Card className="p-5">
      <h2 className="flex items-center gap-2 text-sm font-semibold text-charcoal-900">
        <Scale className="size-4 text-charcoal-500" aria-hidden="true" />
        How the AI decides
      </h2>
      <p className="mt-2 text-xs leading-relaxed text-charcoal-500">Each candidate donation gets a match score out of 100:</p>
      <ul className="mt-3 space-y-2.5">
        {SCORING.map((factor) => (
          <li key={factor.label} className="text-xs">
            <p className="flex justify-between font-medium text-charcoal-800">
              {factor.label}
              <span className="tabular-nums text-charcoal-500">{factor.max} pts</span>
            </p>
            <p className="text-charcoal-500">{factor.text}</p>
          </li>
        ))}
      </ul>
      <h3 className="mt-5 text-xs font-semibold tracking-wide text-charcoal-500 uppercase">Hard rules</h3>
      <ul className="mt-2 space-y-1.5">
        {RULES.map((rule) => (
          <li key={rule} className="flex gap-2 text-xs leading-relaxed text-charcoal-700">
            <ShieldCheck className="mt-0.5 size-3.5 shrink-0 text-emerald-700" aria-hidden="true" />
            {rule}
          </li>
        ))}
      </ul>
      <div className="mt-5 space-y-1.5 border-t border-cream-300/70 pt-4 text-xs text-charcoal-500">
        <p className="font-semibold tracking-wide uppercase">Coverage bar</p>
        {[
          ['bg-emerald-600', 'Delivered'],
          ['bg-amber-400', 'Reserved (approved)'],
          ['bg-[repeating-linear-gradient(135deg,#fb923c_0_4px,#fdba74_4px_8px)]', 'AI-recommended, awaiting you'],
          ['bg-cream-200', 'Not covered'],
        ].map(([swatch, text]) => (
          <p key={text} className="flex items-center gap-2">
            <span className={`h-2.5 w-5 rounded-full ${swatch}`} aria-hidden="true" />
            {text}
          </p>
        ))}
      </div>
    </Card>
  )
}

/** /app/matching for admins: the AI matching dashboard. */
export default function AdminMatching() {
  const { data, error, loading, reload } = useApiResource(getMatchingOverview, 'matching-overview')
  const [running, setRunning] = useState(false)
  const [busyKey, setBusyKey] = useState(null)
  const [feedback, setFeedback] = useState(null)
  const [rejectTarget, setRejectTarget] = useState(null)
  const [approveAllTarget, setApproveAllTarget] = useState(null)

  async function run() {
    setRunning(true)
    setFeedback(null)
    try {
      const result = await runMatching()
      const unmet = result.units_unmet ? ` ${result.units_unmet} requested items have no suitable stock yet.` : ''
      setFeedback({
        tone: 'success',
        text: `Analysed ${result.requests_analysed} open requests: ${result.recommendations} recommendations covering ${result.units_recommended} items.${unmet}`,
      })
      reload()
    } catch (err) {
      setFeedback({ tone: 'error', text: getErrorMessage(err) })
    } finally {
      setRunning(false)
    }
  }

  async function approve(rec) {
    setBusyKey(`rec-${rec.id}`)
    setFeedback(null)
    try {
      const allocation = await approveRecommendation(rec.id)
      setFeedback({
        tone: 'success',
        text: `Approved: ${allocation.quantity} ${allocation.label.toLowerCase()} from donation #${allocation.donation.id} are reserved for ${allocation.request.organization.name}. Assign a volunteer on the Distribution page.`,
      })
      reload()
    } catch (err) {
      setFeedback({ tone: 'error', text: getErrorMessage(err) })
    } finally {
      setBusyKey(null)
    }
  }

  const stats = data?.stats
  const requests = data?.requests ?? []
  const total = (recs) => recs.reduce((sum, r) => sum + r.quantity, 0)

  return (
    <>
      <PageHeader
        eyebrow="AI decision support"
        title="AI matching"
        description="WinterCare AI ranks open requests by priority and recommends which donations should fill them, with the reasons. Nothing is allocated until you approve it."
        actions={
          <Button onClick={run} disabled={running}>
            <Sparkles className="size-4" aria-hidden="true" />
            {running ? 'Analysing…' : 'Run AI matching'}
          </Button>
        }
      />
      <p className="mt-3 text-xs text-charcoal-500">
        {data?.last_run_at ? `Last run ${formatDateTime(data.last_run_at)}` : 'AI matching has not run yet.'}
      </p>

      <div className="mt-5 space-y-4">
        {feedback && (
          <Alert tone={feedback.tone} onDismiss={() => setFeedback(null)}>
            {feedback.text}
          </Alert>
        )}
        {error && <Alert tone="error">{getErrorMessage(error)}</Alert>}
      </div>

      {stats && (
        <div className="mt-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <StatTile label="Open requests" value={stats.open_requests} icon={ClipboardList} hint="Approved and not yet fully allocated" />
          <StatTile
            label="Awaiting your approval"
            value={stats.pending_recommendations}
            icon={Sparkles}
            hint={`${stats.units_recommended} items recommended`}
          />
          <StatTile
            label="Items without stock"
            value={stats.units_unmet}
            icon={Hourglass}
            tone={stats.units_unmet ? 'warning' : 'default'}
            hint="Still needed after the last run"
          />
          <StatTile label="Items in stock" value={stats.units_available} icon={PackageCheck} hint="Approved, not yet allocated" />
        </div>
      )}

      <div className="mt-8 grid items-start gap-6 xl:grid-cols-[minmax(0,1fr)_18rem]">
        <section aria-labelledby="ranked-heading">
          <h2 id="ranked-heading" className="font-display text-xl font-semibold text-charcoal-900">
            Requests by AI priority
          </h2>
          {loading && !data ? (
            <p className="mt-4 text-sm text-charcoal-500">Loading recommendations…</p>
          ) : requests.length === 0 ? (
            <EmptyState
              className="mt-4"
              icon={ClipboardList}
              title="No open requests"
              description="Approve relief requests on the Relief requests page, then run AI matching."
            />
          ) : (
            <ol className="mt-4 space-y-6">
              {requests.map((request, index) => (
                <MatchRequestCard
                  key={request.id}
                  request={request}
                  rank={index + 1}
                  busyKey={busyKey}
                  onApprove={approve}
                  onReject={setRejectTarget}
                  onApproveAll={setApproveAllTarget}
                />
              ))}
            </ol>
          )}
        </section>

        <aside className="space-y-6 xl:sticky xl:top-6" aria-label="Stock and method">
          <StockPanel stock={data?.stock ?? []} />
          <MethodPanel />
        </aside>
      </div>

      <ConfirmDialog
        open={Boolean(rejectTarget)}
        onClose={() => setRejectTarget(null)}
        title="Reject this recommendation?"
        message={
          rejectTarget
            ? `Donation #${rejectTarget.donation.id} will not be suggested for this request again. Its ${rejectTarget.donation.available} ${rejectTarget.label.toLowerCase()} stay available for other requests.`
            : ''
        }
        confirmLabel="Reject recommendation"
        onConfirm={async () => {
          await rejectRecommendation(rejectTarget.id)
          setFeedback({ tone: 'success', text: 'Recommendation rejected. Run AI matching again to look for alternatives.' })
          reload()
        }}
      />
      <ConfirmDialog
        open={Boolean(approveAllTarget)}
        onClose={() => setApproveAllTarget(null)}
        title={approveAllTarget ? `Approve all for request #${approveAllTarget.id}?` : ''}
        message={
          approveAllTarget
            ? `This reserves ${total(approveAllTarget.recommendations)} items from ${approveAllTarget.recommendations
                .map((r) => `donation #${r.donation.id} (${r.quantity})`)
                .join(', ')} for ${approveAllTarget.organization.name}. If any of them is no longer available, nothing is reserved.`
            : ''
        }
        confirmLabel="Approve all"
        cancelLabel="Not now"
        onConfirm={async () => {
          const allocations = await approveAllForRequest(approveAllTarget.id)
          setFeedback({
            tone: 'success',
            text: `Approved ${allocations.length} allocations for request #${approveAllTarget.id}. Assign volunteers on the Distribution page.`,
          })
          reload()
        }}
      />
    </>
  )
}

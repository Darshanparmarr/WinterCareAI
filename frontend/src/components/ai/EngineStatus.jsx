import { Cloud, CloudOff, Cpu } from 'lucide-react'
import { cn } from '../../utils/cn'

/**
 * Where the AI engine runs, for admins: the built-in engine inside the backend, or the AWS
 * Lambda function served by `sam local start-api` (AI_ENGINE=lambda), with its reachability.
 */
export default function EngineStatus({ status, className }) {
  if (!status) return null
  const lambda = status.mode === 'aws-lambda'
  const reachable = status.lambda_reachable

  const { icon: Icon, text, classes } = !lambda
    ? { icon: Cpu, text: `Engine ${status.engine} · built into the backend`, classes: 'bg-cream-100 text-charcoal-700 ring-cream-300' }
    : reachable
      ? { icon: Cloud, text: `Engine ${status.engine} · AWS Lambda via SAM local · connected`, classes: 'bg-frost-50 text-frost-700 ring-frost-200' }
      : { icon: CloudOff, text: 'AWS Lambda not reachable · using the built-in engine', classes: 'bg-amber-50 text-amber-900 ring-amber-200' }

  return (
    <span
      className={cn('inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ring-1 ring-inset', classes, className)}
      title={status.detail ?? (lambda ? status.lambda_url : undefined)}
    >
      {lambda && reachable && <span className="size-1.5 rounded-full bg-emerald-500" aria-hidden="true" />}
      <Icon className="size-3.5" aria-hidden="true" />
      {text}
    </span>
  )
}

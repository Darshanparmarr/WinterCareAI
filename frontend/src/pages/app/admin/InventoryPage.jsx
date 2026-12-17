import { ArrowDownLeft, ArrowUpRight, Boxes, Clock, PackageCheck, TriangleExclamationPoint } from 'lucide-react'
import Alert from '../../../components/ui/Alert'
import Badge from '../../../components/ui/Badge'
import PageHeader from '../../../components/ui/PageHeader'
import StatTile from '../../../components/ui/StatTile'
import { Table, Td, Th } from '../../../components/ui/Table'
import { useApiResource } from '../../../hooks/useApiResource'
import { useMeta } from '../../../hooks/useMeta'
import { getInventory } from '../../../services/adminService'
import { cn } from '../../../utils/cn'
import { getErrorMessage } from '../../../utils/errors'
import { formatDateTime, statusLabel } from '../../../utils/format'

const MOVEMENT_TONE = { RECEIVED: 'green', ALLOCATED: 'amber', RELEASED: 'frost', DISTRIBUTED: 'green', WITHDRAWN: 'red' }
const INCOMING = new Set(['RECEIVED', 'RELEASED'])

function Coverage({ row }) {
  if (row.open_demand === 0) return <span className="text-xs text-charcoal-400">No open demand</span>
  if (row.shortfall > 0) return <Badge tone="red">Short by {row.shortfall}</Badge>
  return <Badge tone="green">Covered</Badge>
}

export default function InventoryPage() {
  const { data, error, loading } = useApiResource(getInventory, 'inventory')
  const { labels } = useMeta()

  if (loading && !data) return <p className="text-sm text-charcoal-500">Loading inventory…</p>
  if (error) return <Alert tone="error">{getErrorMessage(error)}</Alert>

  const { totals, categories, recent_movements: movements } = data
  const reserved = totals.allocated - totals.delivered

  return (
    <>
      <PageHeader
        title="Inventory"
        description="Live stock of approved winter essentials, compared with what approved relief requests still need."
      />

      <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatTile label="Available now" value={totals.available} icon={Boxes} hint="Approved and not yet allocated" />
        <StatTile label="Reserved for requests" value={reserved} icon={Clock} hint="Allocated, awaiting delivery" />
        <StatTile label="Delivered" value={totals.delivered} icon={PackageCheck} hint="Handed over to organizations" />
        <StatTile
          label="Shortfall"
          value={totals.shortfall}
          icon={TriangleExclamationPoint}
          tone={totals.shortfall > 0 ? 'warning' : 'default'}
          hint="Open demand not covered by stock"
        />
      </div>

      <h2 className="mt-10 font-display text-xl font-semibold">Stock by category</h2>
      <Table caption="Stock by category" className="mt-4">
        <thead>
          <tr>
            <Th>Category</Th>
            <Th className="text-right">Awaiting review</Th>
            <Th className="text-right">Received</Th>
            <Th className="text-right">Allocated</Th>
            <Th className="text-right">Delivered</Th>
            <Th className="text-right">Available</Th>
            <Th className="text-right">Open demand</Th>
            <Th>Coverage</Th>
          </tr>
        </thead>
        <tbody>
          {categories.map((row) => {
            const empty = row.received + row.pending_review + row.open_demand === 0
            return (
              <tr key={row.category} className={cn(empty && 'text-charcoal-400')}>
                <Td className={cn('font-medium', empty ? 'text-charcoal-400' : 'text-charcoal-900')}>{row.label}</Td>
                {['pending_review', 'received', 'allocated', 'delivered'].map((key) => (
                  <Td key={key} className="text-right tabular-nums">
                    {row[key]}
                  </Td>
                ))}
                <Td className={cn('text-right font-semibold tabular-nums', !empty && 'text-charcoal-900')}>{row.available}</Td>
                <Td className="text-right tabular-nums">{row.open_demand}</Td>
                <Td>
                  <Coverage row={row} />
                </Td>
              </tr>
            )
          })}
        </tbody>
      </Table>

      <h2 className="mt-10 font-display text-xl font-semibold">Recent stock movements</h2>
      <p className="mt-1 text-sm text-charcoal-500">An append-only audit trail of every change to inventory.</p>
      {movements.length === 0 ? (
        <p className="mt-4 text-sm text-charcoal-500">No movements yet. Approving a donation adds its items here.</p>
      ) : (
        <ul className="mt-4 divide-y divide-cream-200 rounded-2xl border border-cream-300/70 bg-cream-50">
          {movements.map((movement) => {
            const incoming = INCOMING.has(movement.movement_type)
            const Arrow = incoming ? ArrowDownLeft : ArrowUpRight
            return (
              <li key={movement.id} className="flex flex-wrap items-center gap-x-4 gap-y-1 px-4 py-3 text-sm">
                <Arrow className={cn('size-4', incoming ? 'text-emerald-700' : 'text-orange-700')} aria-hidden="true" />
                <Badge tone={MOVEMENT_TONE[movement.movement_type]}>{statusLabel(movement.movement_type)}</Badge>
                <span className="font-medium text-charcoal-900 tabular-nums">
                  {incoming ? '+' : '−'}
                  {movement.quantity} {labels.category[movement.category] ?? movement.category}
                </span>
                <span className="text-charcoal-500">from donation #{movement.donation_id}</span>
                <span className="ml-auto text-xs text-charcoal-500">
                  {movement.actor_name && `${movement.actor_name} · `}
                  {formatDateTime(movement.created_at)}
                </span>
              </li>
            )
          })}
        </ul>
      )}
    </>
  )
}

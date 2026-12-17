import { useMeta } from '../../hooks/useMeta'

/** Per-category progress for a relief request: delivered and reserved vs requested. */
export default function RequestItemProgress({ items }) {
  const { labels } = useMeta()
  return (
    <ul className="space-y-3">
      {items.map((item) => {
        const fulfilled = (item.quantity_fulfilled / item.quantity_requested) * 100
        const reserved = ((item.quantity_allocated - item.quantity_fulfilled) / item.quantity_requested) * 100
        return (
          <li key={item.id}>
            <div className="flex justify-between gap-3 text-sm">
              <span className="font-medium text-charcoal-900">{labels.category[item.category] ?? item.category}</span>
              <span className="text-charcoal-500 tabular-nums">
                {item.quantity_fulfilled} delivered · {item.quantity_remaining} still needed of {item.quantity_requested}
              </span>
            </div>
            <div
              className="mt-1.5 flex h-2 overflow-hidden rounded-full bg-cream-200"
              role="img"
              aria-label={`${item.quantity_fulfilled} of ${item.quantity_requested} delivered, ${item.quantity_allocated - item.quantity_fulfilled} reserved`}
            >
              <div className="h-full bg-emerald-600" style={{ width: `${fulfilled}%` }} />
              <div className="h-full bg-amber-400" style={{ width: `${reserved}%` }} />
            </div>
          </li>
        )
      })}
    </ul>
  )
}

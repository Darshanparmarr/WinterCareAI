import { useMeta } from '../../hooks/useMeta'

/** Compact summary of donation items: "15 × Blankets · Good". */
export default function ItemChips({ items }) {
  const { labels } = useMeta()
  return (
    <ul className="flex flex-wrap gap-1.5">
      {items.map((item) => (
        <li
          key={item.id}
          className="inline-flex items-center gap-1 rounded-lg bg-cream-200/70 px-2 py-1 text-xs text-charcoal-700"
        >
          <span className="font-semibold tabular-nums text-charcoal-900">{item.quantity} ×</span>
          {labels.category[item.category] ?? item.category}
          {item.condition && (
            <span className="text-charcoal-500">· {labels.condition[item.condition] ?? item.condition}</span>
          )}
        </li>
      ))}
    </ul>
  )
}

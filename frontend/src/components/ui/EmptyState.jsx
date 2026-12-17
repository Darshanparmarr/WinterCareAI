import { cn } from '../../utils/cn'

/** Friendly placeholder for an empty list, with an optional call to action. */
export default function EmptyState({ icon: Icon, title, description, action, className }) {
  return (
    <div
      className={cn(
        'flex flex-col items-center rounded-2xl border border-dashed border-cream-300 px-6 py-14 text-center',
        className,
      )}
    >
      {Icon && (
        <span className="grid size-12 place-items-center rounded-2xl bg-frost-100 text-frost-700">
          <Icon className="size-6" aria-hidden="true" />
        </span>
      )}
      <h3 className="mt-4 font-semibold text-charcoal-900">{title}</h3>
      {description && <p className="mt-1 max-w-sm text-sm text-charcoal-500">{description}</p>}
      {action && <div className="mt-5">{action}</div>}
    </div>
  )
}

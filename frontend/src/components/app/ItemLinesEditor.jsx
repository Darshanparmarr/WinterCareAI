import { Plus, Trash2 } from 'lucide-react'
import { MAX_LINES, newLine } from '../../utils/itemLines'
import SelectField from '../ui/SelectField'

/**
 * Editable list of item lines: category (+ condition for donations) + quantity.
 * `lines` is controlled by the parent; each change calls `onChange(newLines)`.
 */
export default function ItemLinesEditor({ lines, onChange, withCondition, categories, conditions, maxQuantity, error }) {
  const update = (index, field, value) =>
    onChange(lines.map((line, i) => (i === index ? { ...line, [field]: value } : line)))
  const remove = (index) => onChange(lines.filter((_, i) => i !== index))

  return (
    <fieldset aria-describedby={error ? 'item-lines-error' : undefined}>
      <legend className="mb-2 text-sm font-medium text-charcoal-800">Items</legend>

      <ul className="space-y-2">
        {lines.map((line, index) => (
          <li
            key={line.key}
            className="grid grid-cols-2 gap-2 rounded-xl border border-cream-300 bg-cream-100/60 p-2.5 sm:grid-cols-[1.5fr_1fr_6rem_auto] sm:items-center"
          >
            <SelectField
              label={`Item ${index + 1} type`}
              hideLabel
              placeholder="Item type"
              options={categories}
              value={line.category}
              onChange={(event) => update(index, 'category', event.target.value)}
              className="col-span-2 sm:col-span-1"
            />
            {withCondition && (
              <SelectField
                label={`Item ${index + 1} condition`}
                hideLabel
                placeholder="Condition"
                options={conditions}
                value={line.condition}
                onChange={(event) => update(index, 'condition', event.target.value)}
              />
            )}
            <input
              type="number"
              inputMode="numeric"
              min={1}
              max={maxQuantity}
              placeholder="Qty"
              aria-label={`Item ${index + 1} quantity`}
              value={line.quantity}
              onChange={(event) => update(index, 'quantity', event.target.value)}
              className="h-11 w-full rounded-xl border border-cream-300 bg-white px-3 text-sm tabular-nums focus:border-orange-600 focus:ring-4 focus:ring-orange-100 focus:outline-none"
            />
            <button
              type="button"
              onClick={() => remove(index)}
              disabled={lines.length === 1}
              className="col-span-2 inline-flex h-10 items-center justify-center gap-1.5 rounded-lg text-sm text-charcoal-500 hover:bg-cream-200 hover:text-red-700 disabled:invisible sm:col-span-1 sm:size-10"
              aria-label={`Remove item ${index + 1}`}
            >
              <Trash2 className="size-4" aria-hidden="true" />
              <span className="sm:hidden">Remove</span>
            </button>
          </li>
        ))}
      </ul>

      {error && (
        <p id="item-lines-error" className="mt-2 text-xs text-red-700">
          {error}
        </p>
      )}

      {lines.length < MAX_LINES && (
        <button
          type="button"
          onClick={() => onChange([...lines, newLine()])}
          className="mt-3 inline-flex items-center gap-1.5 rounded-lg px-2 py-1 text-sm font-semibold text-orange-700 hover:bg-orange-50"
        >
          <Plus className="size-4" aria-hidden="true" />
          Add another item
        </button>
      )}
    </fieldset>
  )
}

import { Sparkles } from 'lucide-react'
import { useState } from 'react'
import ItemLinesEditor from '../../../components/app/ItemLinesEditor'
import Alert from '../../../components/ui/Alert'
import Button from '../../../components/ui/Button'
import SelectField from '../../../components/ui/SelectField'
import TextAreaField from '../../../components/ui/TextAreaField'
import { useFieldErrors } from '../../../hooks/useFieldErrors'
import { useMeta } from '../../../hooks/useMeta'
import { createDonation } from '../../../services/donationService'
import { classifyDescription } from '../../../services/matchingService'
import { getErrorMessage } from '../../../utils/errors'
import { linesToPayload, MAX_LINES, newLine } from '../../../utils/itemLines'
import { itemLinesError } from '../../../utils/validation'

const MAX_QUANTITY = 1000

/** Turn the AI's reading of the description into editable item lines. */
function linesFromClassification(result) {
  return result.items.slice(0, MAX_LINES).map((item) => ({
    ...newLine(),
    category: item.category,
    condition: item.condition ?? '',
    quantity: item.quantity ? String(Math.min(item.quantity, MAX_QUANTITY)) : '',
  }))
}

/** What the donor should check after the AI filled in the lines. */
function fillMessage(result) {
  if (result.items.length === 0) {
    return { tone: 'warning', text: 'No winter items were recognised. Add the items below yourself.' }
  }
  const missing = result.items.some((item) => !item.quantity || !item.condition)
  const parts = [`Filled in ${result.items.length} item${result.items.length === 1 ? '' : 's'} from your description.`]
  if (missing) parts.push('Fill in the quantities or conditions you did not mention.')
  parts.push('Please check them before submitting.')
  parts.push(...result.warnings)
  return { tone: missing || result.warnings.length > 0 ? 'warning' : 'info', text: parts.join(' ') }
}

/** Form for a donor to submit a donation. Calls onCreated(donation) on success. */
export default function DonationForm({ onCreated, onCancel }) {
  const { meta } = useMeta()
  const [description, setDescription] = useState('')
  const [city, setCity] = useState('')
  const [lines, setLines] = useState(() => [newLine()])
  const [errors, setErrors, clearError] = useFieldErrors()
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [filling, setFilling] = useState(false)
  const [fillNote, setFillNote] = useState(null)

  async function handleFill() {
    if (description.trim().length < 5) {
      setErrors((current) => ({ ...current, description: 'Describe your donation first, e.g. "10 blankets, brand new".' }))
      return
    }
    setFilling(true)
    setFillNote(null)
    try {
      const result = await classifyDescription(description.trim())
      if (result.items.length > 0) {
        setLines(linesFromClassification(result))
        clearError('items')
      }
      setFillNote(fillMessage(result))
    } catch (error) {
      setFillNote({ tone: 'error', text: getErrorMessage(error) })
    } finally {
      setFilling(false)
    }
  }

  async function handleSubmit(event) {
    event.preventDefault()
    const found = {}
    if (description.trim().length < 5) found.description = 'Describe your donation in a few words.'
    if (!city) found.city = 'Choose where the items can be picked up.'
    const linesError = itemLinesError(lines, { withCondition: true, maxQuantity: MAX_QUANTITY })
    if (linesError) found.items = linesError
    setErrors(found)
    setFormError('')
    if (Object.keys(found).length > 0) return

    setSubmitting(true)
    try {
      const donation = await createDonation({
        description: description.trim(),
        pickupCity: city,
        items: linesToPayload(lines, { withCondition: true }),
      })
      onCreated(donation)
    } catch (error) {
      setFormError(getErrorMessage(error))
      setSubmitting(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} noValidate className="space-y-5">
      {formError && <Alert tone="error">{formError}</Alert>}

      <div>
        <TextAreaField
          label="What would you like to donate?"
          placeholder="e.g. 10 warm blankets and 5 woollen sweaters in good condition"
          hint="Mention the items, how many, and their condition."
          maxLength={1000}
          value={description}
          onChange={(event) => {
            setDescription(event.target.value)
            clearError('description')
          }}
          error={errors.description}
        />
        <div className="mt-2 flex justify-end">
          <Button variant="secondary" size="sm" onClick={handleFill} disabled={filling}>
            <Sparkles className="size-4 text-orange-700" aria-hidden="true" />
            {filling ? 'Reading…' : 'Fill items from description'}
          </Button>
        </div>
      </div>

      <SelectField
        label="Pickup city"
        placeholder={meta ? 'Select a city' : 'Loading…'}
        options={(meta?.cities ?? []).map((c) => ({ value: c.name, label: `${c.name}, ${c.state}` }))}
        value={city}
        onChange={(event) => {
          setCity(event.target.value)
          clearError('city')
        }}
        error={errors.city}
      />

      {fillNote && (
        <Alert tone={fillNote.tone} onDismiss={() => setFillNote(null)}>
          {fillNote.text}
        </Alert>
      )}

      <ItemLinesEditor
        lines={lines}
        onChange={(next) => {
          setLines(next)
          clearError('items')
        }}
        withCondition
        categories={meta?.categories ?? []}
        conditions={meta?.conditions ?? []}
        maxQuantity={MAX_QUANTITY}
        error={errors.items}
      />

      <div className="flex justify-end gap-2 border-t border-cream-300 pt-5">
        <Button variant="ghost" onClick={onCancel}>
          Cancel
        </Button>
        <Button type="submit" disabled={submitting}>
          {submitting ? 'Submitting…' : 'Submit donation'}
        </Button>
      </div>
    </form>
  )
}

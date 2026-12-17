import { useState } from 'react'
import ItemLinesEditor from '../../../components/app/ItemLinesEditor'
import VoiceRequestPanel from '../../../components/voice/VoiceRequestPanel'
import Alert from '../../../components/ui/Alert'
import Button from '../../../components/ui/Button'
import SelectField from '../../../components/ui/SelectField'
import TextAreaField from '../../../components/ui/TextAreaField'
import TextField from '../../../components/ui/TextField'
import { useFieldErrors } from '../../../hooks/useFieldErrors'
import { useMeta } from '../../../hooks/useMeta'
import { createRequest } from '../../../services/requestService'
import { getErrorMessage } from '../../../utils/errors'
import { linesToPayload, MAX_LINES, newLine } from '../../../utils/itemLines'
import { itemLinesError } from '../../../utils/validation'

const MAX_QUANTITY = 5000
const MAX_DESCRIPTION = 1000

/** The description keeps the organization's own words; other languages get an English summary for the reviewer. */
function describe(text, draft) {
  if (draft.language === 'en') return text
  const withSummary = `${text}\n\nIn English (WinterCare AI): ${draft.summary_en}`
  return withSummary.length <= MAX_DESCRIPTION ? withSummary : text
}

/** "title, urgency and 2 items" */
function filledFields(draft) {
  const fields = ['title', 'description']
  if (draft.urgency) fields.push('urgency')
  if (draft.people_affected) fields.push('people affected')
  if (draft.city) fields.push('city')
  if (draft.items.length) fields.push(`${draft.items.length} item${draft.items.length === 1 ? '' : 's'}`)
  return `${fields.slice(0, -1).join(', ')} and ${fields.at(-1)}`
}

/** Form for a verified organization to submit a relief request. */
export default function RequestForm({ defaultCity, onCreated, onCancel }) {
  const { meta } = useMeta()
  const [form, setForm] = useState({ title: '', description: '', urgency: '', peopleAffected: '', city: defaultCity })
  const [lines, setLines] = useState(() => [newLine()])
  const [errors, setErrors, clearError] = useFieldErrors()
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [filledNote, setFilledNote] = useState('')

  const update = (field) => (event) => {
    setForm((current) => ({ ...current, [field]: event.target.value }))
    clearError(field)
  }
  const updateLines = (next) => {
    setLines(next)
    clearError('items')
  }

  /** Fill the form from what was said; the organization checks it before submitting. */
  function applyDraft(draft, text) {
    const cities = (meta?.cities ?? []).map((c) => c.name)
    setForm((current) => ({
      ...current,
      title: draft.title,
      description: describe(text, draft),
      urgency: draft.urgency ?? current.urgency,
      peopleAffected: draft.people_affected ? String(draft.people_affected) : current.peopleAffected,
      city: draft.city && cities.includes(draft.city) ? draft.city : current.city,
    }))
    if (draft.items.length > 0) {
      setLines(
        draft.items.slice(0, MAX_LINES).map((item) => ({
          ...newLine(),
          category: item.category,
          quantity: item.quantity ? String(Math.min(item.quantity, MAX_QUANTITY)) : '',
        })),
      )
    }
    setErrors({})
    setFilledNote(`Filled in the ${filledFields(draft)} from what you said. Check every field before submitting.`)
  }

  async function handleSubmit(event) {
    event.preventDefault()
    const found = {}
    if (form.title.trim().length < 3) found.title = 'Give the request a short title.'
    if (form.description.trim().length < 10) found.description = 'Describe the need in at least 10 characters.'
    if (!form.urgency) found.urgency = 'Choose how urgent this is.'
    const people = form.peopleAffected === '' ? null : Number(form.peopleAffected)
    if (people !== null && (!Number.isInteger(people) || people < 1)) found.peopleAffected = 'Enter a whole number, or leave it empty.'
    const linesError = itemLinesError(lines, { withCondition: false, maxQuantity: MAX_QUANTITY })
    if (linesError) found.items = linesError
    setErrors(found)
    setFormError('')
    if (Object.keys(found).length > 0) return

    setSubmitting(true)
    try {
      const request = await createRequest({
        ...form,
        title: form.title.trim(),
        description: form.description.trim(),
        items: linesToPayload(lines, { withCondition: false }),
      })
      onCreated(request)
    } catch (error) {
      setFormError(getErrorMessage(error))
      setSubmitting(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} noValidate className="space-y-5">
      {formError && <Alert tone="error">{formError}</Alert>}

      <VoiceRequestPanel onDraft={applyDraft} />
      {filledNote && (
        <Alert tone="info" onDismiss={() => setFilledNote('')}>
          {filledNote}
        </Alert>
      )}

      <TextField label="Title" placeholder="e.g. Blankets for our night shelter" maxLength={120} value={form.title} onChange={update('title')} error={errors.title} />
      <TextAreaField
        label="What is the situation?"
        placeholder="Who needs help, where, and why now?"
        maxLength={MAX_DESCRIPTION}
        rows={form.description.includes('\n') ? 5 : 3}
        value={form.description}
        onChange={update('description')}
        error={errors.description}
      />
      <div className="grid gap-5 sm:grid-cols-3">
        <SelectField
          label="Urgency"
          placeholder="Select"
          options={meta?.urgencies ?? []}
          value={form.urgency}
          onChange={update('urgency')}
          error={errors.urgency}
        />
        <TextField
          label="People affected"
          type="number"
          min={1}
          inputMode="numeric"
          placeholder="Optional"
          value={form.peopleAffected}
          onChange={update('peopleAffected')}
          error={errors.peopleAffected}
        />
        <SelectField
          label="City"
          options={(meta?.cities ?? []).map((c) => ({ value: c.name, label: c.name }))}
          value={form.city}
          onChange={update('city')}
        />
      </div>

      <ItemLinesEditor
        lines={lines}
        onChange={updateLines}
        withCondition={false}
        categories={meta?.categories ?? []}
        maxQuantity={MAX_QUANTITY}
        error={errors.items}
      />

      <div className="flex justify-end gap-2 border-t border-cream-300 pt-5">
        <Button variant="ghost" onClick={onCancel}>
          Cancel
        </Button>
        <Button type="submit" disabled={submitting}>
          {submitting ? 'Submitting…' : 'Submit request'}
        </Button>
      </div>
    </form>
  )
}

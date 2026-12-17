import { useState } from 'react'
import ItemLinesEditor from '../../../components/app/ItemLinesEditor'
import Alert from '../../../components/ui/Alert'
import Button from '../../../components/ui/Button'
import SelectField from '../../../components/ui/SelectField'
import TextAreaField from '../../../components/ui/TextAreaField'
import TextField from '../../../components/ui/TextField'
import { useFieldErrors } from '../../../hooks/useFieldErrors'
import { useMeta } from '../../../hooks/useMeta'
import { createRequest } from '../../../services/requestService'
import { getErrorMessage } from '../../../utils/errors'
import { linesToPayload, newLine } from '../../../utils/itemLines'
import { itemLinesError } from '../../../utils/validation'

const MAX_QUANTITY = 5000

/** Form for a verified organization to submit a relief request. */
export default function RequestForm({ defaultCity, onCreated, onCancel }) {
  const { meta } = useMeta()
  const [form, setForm] = useState({ title: '', description: '', urgency: '', peopleAffected: '', city: defaultCity })
  const [lines, setLines] = useState(() => [newLine()])
  const [errors, setErrors, clearError] = useFieldErrors()
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const update = (field) => (event) => {
    setForm((current) => ({ ...current, [field]: event.target.value }))
    clearError(field)
  }
  const updateLines = (next) => {
    setLines(next)
    clearError('items')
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

      <TextField label="Title" placeholder="e.g. Blankets for our night shelter" maxLength={120} value={form.title} onChange={update('title')} error={errors.title} />
      <TextAreaField
        label="What is the situation?"
        placeholder="Who needs help, where, and why now?"
        maxLength={1000}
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

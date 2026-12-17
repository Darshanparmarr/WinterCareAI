import { useState } from 'react'
import { getErrorMessage } from '../../utils/errors'
import Alert from '../ui/Alert'
import Button from '../ui/Button'
import Modal from '../ui/Modal'
import TextAreaField from '../ui/TextAreaField'

/** Asks for a reason (e.g. when rejecting) and calls `onSubmit(reason)`. */
export default function ReasonDialog({ open, onClose, title, description, confirmLabel = 'Reject', onSubmit }) {
  const [reason, setReason] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const close = () => {
    setReason('')
    setError('')
    onClose()
  }

  async function handleSubmit(event) {
    event.preventDefault()
    if (reason.trim().length < 3) {
      setError('Please give a short reason (at least 3 characters).')
      return
    }
    setSubmitting(true)
    try {
      await onSubmit(reason.trim())
      setReason('')
      setError('')
      onClose()
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <Modal open={open} onClose={close} title={title} description={description}>
      <form onSubmit={handleSubmit} noValidate className="space-y-5">
        {error && <Alert tone="error">{error}</Alert>}
        <TextAreaField
          label="Reason"
          hint="This is shown to the person who submitted it."
          value={reason}
          maxLength={300}
          onChange={(event) => {
            setReason(event.target.value)
            setError('')
          }}
        />
        <div className="flex justify-end gap-2">
          <Button variant="ghost" onClick={close}>
            Cancel
          </Button>
          <Button type="submit" variant="dark" disabled={submitting}>
            {submitting ? 'Saving…' : confirmLabel}
          </Button>
        </div>
      </form>
    </Modal>
  )
}

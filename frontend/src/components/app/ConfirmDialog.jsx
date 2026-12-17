import { useState } from 'react'
import { getErrorMessage } from '../../utils/errors'
import Alert from '../ui/Alert'
import Button from '../ui/Button'
import Modal from '../ui/Modal'

/** "Are you sure?" dialog that runs `onConfirm()` and shows any error it raises. */
export default function ConfirmDialog({
  open,
  onClose,
  title,
  message,
  confirmLabel = 'Confirm',
  cancelLabel = 'Keep it',
  onConfirm,
}) {
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const close = () => {
    setError('')
    onClose()
  }

  async function confirm() {
    setBusy(true)
    try {
      await onConfirm()
      setError('')
      onClose()
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <Modal open={open} onClose={close} title={title}>
      <div className="space-y-5">
        {error && <Alert tone="error">{error}</Alert>}
        <p className="text-sm leading-relaxed text-charcoal-700">{message}</p>
        <div className="flex justify-end gap-2">
          <Button variant="ghost" onClick={close}>
            {cancelLabel}
          </Button>
          <Button variant="dark" onClick={confirm} disabled={busy}>
            {busy ? 'Working…' : confirmLabel}
          </Button>
        </div>
      </div>
    </Modal>
  )
}

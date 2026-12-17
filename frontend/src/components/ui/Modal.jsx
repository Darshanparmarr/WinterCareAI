import { X } from 'lucide-react'
import { useEffect, useRef } from 'react'
import { cn } from '../../utils/cn'

/**
 * Accessible modal built on the native <dialog> element (focus trapping, Escape to close
 * and a backdrop come from the browser). Controlled by `open`; `onClose` is called on
 * Escape, backdrop click or the close button.
 */
export default function Modal({ open, onClose, title, description, size = 'md', children }) {
  const dialogRef = useRef(null)

  useEffect(() => {
    const dialog = dialogRef.current
    if (!dialog) return
    if (open && !dialog.open) dialog.showModal()
    if (!open && dialog.open) dialog.close()
  }, [open])

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby="modal-title"
      onCancel={(event) => {
        event.preventDefault() // keep React in control of `open`
        onClose()
      }}
      onClick={(event) => {
        if (event.target === dialogRef.current) onClose() // click on the backdrop
      }}
      className={cn(
        'm-auto max-h-[calc(100dvh-2rem)] w-[calc(100%-2rem)] overflow-y-auto rounded-2xl bg-cream-50 p-0 text-charcoal-900 shadow-2xl',
        'backdrop:bg-charcoal-900/45 backdrop:backdrop-blur-[2px]',
        size === 'lg' ? 'max-w-2xl' : 'max-w-lg',
      )}
    >
      {open && (
        <div className="p-6 sm:p-7">
          <div className="flex items-start justify-between gap-4">
            <div>
              <h2 id="modal-title" className="font-display text-xl font-semibold">
                {title}
              </h2>
              {description && <p className="mt-1 text-sm text-charcoal-500">{description}</p>}
            </div>
            <button
              type="button"
              onClick={onClose}
              className="-mt-1 -mr-2 grid size-9 shrink-0 place-items-center rounded-lg text-charcoal-500 hover:bg-cream-200 hover:text-charcoal-900"
              aria-label="Close"
            >
              <X className="size-5" />
            </button>
          </div>
          <div className="mt-6">{children}</div>
        </div>
      )}
    </dialog>
  )
}

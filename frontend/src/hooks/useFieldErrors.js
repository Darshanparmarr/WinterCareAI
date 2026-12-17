import { useCallback, useState } from 'react'

/**
 * Per-field validation errors for a form. Errors are set on submit and each one disappears
 * as soon as the user edits the field it belongs to, so fixed fields stop showing red.
 * Returns [errors, setErrors, clearError].
 */
export function useFieldErrors() {
  const [errors, setErrors] = useState({})
  const clearError = useCallback((field) => {
    setErrors((current) => {
      if (!current[field]) return current
      const { [field]: _removed, ...rest } = current
      return rest
    })
  }, [])
  return [errors, setErrors, clearError]
}

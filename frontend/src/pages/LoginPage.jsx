import { CircleX, Info, Lock, Mail } from 'lucide-react'
import { useState } from 'react'
import { Link, Navigate, useLocation } from 'react-router'
import AuthShell from '../components/auth/AuthShell'
import Button from '../components/ui/Button'
import TextField from '../components/ui/TextField'
import { useAuth } from '../hooks/useAuth'
import { useFieldErrors } from '../hooks/useFieldErrors'
import { DEMO_ACCOUNTS, DEMO_PASSWORD } from '../services/authService'
import { getErrorMessage } from '../utils/errors'
import { ROLE_META } from '../utils/roles'
import { isValidEmail } from '../utils/validation'

const SHOW_DEMO_ACCOUNTS = import.meta.env.VITE_SHOW_DEMO_ACCOUNTS !== 'false'

function validate({ email, password }) {
  const errors = {}
  if (!isValidEmail(email)) errors.email = 'Enter a valid email address.'
  if (!password) errors.password = 'Enter your password.'
  return errors
}

export default function LoginPage() {
  const { login, isAuthenticated, notice } = useAuth()
  const location = useLocation()
  const [form, setForm] = useState({ email: '', password: '' })
  const [errors, setErrors, clearError] = useFieldErrors()
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  // Once signed in, go to the page the user originally asked for (or the dashboard).
  if (isAuthenticated) {
    return <Navigate to={location.state?.from ?? '/app'} replace />
  }

  const update = (field) => (event) => {
    setForm((current) => ({ ...current, [field]: event.target.value }))
    clearError(field)
  }

  async function signIn(credentials) {
    setFormError('')
    setSubmitting(true)
    try {
      await login(credentials)
    } catch (error) {
      setFormError(getErrorMessage(error))
      setSubmitting(false)
    }
  }

  function handleSubmit(event) {
    event.preventDefault()
    const found = validate(form)
    setErrors(found)
    if (Object.keys(found).length === 0) signIn(form)
  }

  return (
    <AuthShell title="Welcome back" subtitle="Log in to continue coordinating winter relief.">
      <form onSubmit={handleSubmit} noValidate className="space-y-5">
        {notice && !formError && (
          <p role="status" className="flex items-center gap-2 rounded-xl bg-frost-50 px-4 py-3 text-sm text-frost-700">
            <Info className="size-4 shrink-0" aria-hidden="true" />
            {notice}
          </p>
        )}
        {formError && (
          <p role="alert" className="flex items-center gap-2 rounded-xl bg-red-50 px-4 py-3 text-sm text-red-800">
            <CircleX className="size-4 shrink-0" aria-hidden="true" />
            {formError}
          </p>
        )}
        <TextField
          label="Email"
          type="email"
          name="email"
          autoComplete="email"
          icon={Mail}
          placeholder="you@example.com"
          value={form.email}
          onChange={update('email')}
          error={errors.email}
        />
        <TextField
          label="Password"
          type="password"
          name="password"
          autoComplete="current-password"
          icon={Lock}
          placeholder="Your password"
          value={form.password}
          onChange={update('password')}
          error={errors.password}
        />
        <Button type="submit" size="lg" className="w-full" disabled={submitting}>
          {submitting ? 'Logging in…' : 'Log in'}
        </Button>
      </form>

      <p className="mt-6 text-center text-sm text-charcoal-500">
        New to WinterCare AI?{' '}
        <Link to="/register" className="font-semibold text-orange-700 hover:text-orange-800">
          Create an account
        </Link>
      </p>

      {SHOW_DEMO_ACCOUNTS && (
        <section aria-labelledby="demo-heading" className="mt-10 border-t border-cream-300 pt-6">
          <h2 id="demo-heading" className="text-sm font-semibold text-charcoal-900">
            Explore with a demo account
          </h2>
          <p className="mt-1 text-xs text-charcoal-500">
            One click signs you in. Password for all demo accounts:{' '}
            <code className="rounded bg-cream-200 px-1.5 py-0.5 text-charcoal-700">{DEMO_PASSWORD}</code>
          </p>
          <div className="mt-4 grid grid-cols-2 gap-2">
            {DEMO_ACCOUNTS.map((account) => {
              const { icon: Icon, label } = ROLE_META[account.role]
              return (
                <button
                  key={account.email}
                  type="button"
                  disabled={submitting}
                  onClick={() => signIn({ email: account.email, password: DEMO_PASSWORD })}
                  className="flex items-center gap-2.5 rounded-xl border border-cream-300 bg-white px-3 py-2.5 text-left text-sm transition-colors hover:border-orange-300 hover:bg-orange-50/50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-orange-700 disabled:opacity-60"
                >
                  <Icon className="size-4 shrink-0 text-orange-700" aria-hidden="true" />
                  <span className="truncate font-medium text-charcoal-800">{label}</span>
                </button>
              )
            })}
          </div>
        </section>
      )}
    </AuthShell>
  )
}

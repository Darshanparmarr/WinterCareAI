import { BuildingComplex, CircleX, Info, Lock, Mail, User } from 'lucide-react'
import { useState } from 'react'
import { Link, Navigate, useSearchParams } from 'react-router'
import AuthShell from '../components/auth/AuthShell'
import Button from '../components/ui/Button'
import SelectField from '../components/ui/SelectField'
import TextField from '../components/ui/TextField'
import { useAuth } from '../hooks/useAuth'
import { useFieldErrors } from '../hooks/useFieldErrors'
import { useMeta } from '../hooks/useMeta'
import { cn } from '../utils/cn'
import { getErrorMessage } from '../utils/errors'
import { ROLE_META, ROLES, SELF_REGISTER_ROLES } from '../utils/roles'
import { isValidEmail, PASSWORD_HINT, passwordError } from '../utils/validation'

const EMPTY_FORM = { name: '', organizationName: '', city: '', email: '', password: '', confirmPassword: '' }

function validate(form, role) {
  const errors = {}
  if (form.name.trim().length < 2) errors.name = 'Enter your full name.'
  if (role === ROLES.ORGANIZATION) {
    if (form.organizationName.trim().length < 2) errors.organizationName = 'Enter your organization’s name.'
    if (!form.city) errors.city = 'Choose the city you operate in.'
  }
  if (!isValidEmail(form.email)) errors.email = 'Enter a valid email address.'
  const weak = passwordError(form.password)
  if (weak) errors.password = weak
  if (form.confirmPassword !== form.password) errors.confirmPassword = 'Passwords do not match.'
  return errors
}

function RoleSelector({ value, onChange }) {
  return (
    <fieldset>
      <legend className="mb-2 text-sm font-medium text-charcoal-800">I want to join as</legend>
      <div className="grid gap-2 sm:grid-cols-3">
        {SELF_REGISTER_ROLES.map((role) => {
          const { icon: Icon, label } = ROLE_META[role]
          const selected = value === role
          return (
            <label
              key={role}
              className={cn(
                'flex cursor-pointer items-center gap-2.5 rounded-xl border bg-white px-3 py-3 text-sm transition-colors sm:flex-col sm:items-start sm:gap-2',
                'has-[:focus-visible]:ring-4 has-[:focus-visible]:ring-orange-100',
                selected ? 'border-orange-600 bg-orange-50/60' : 'border-cream-300 hover:border-orange-300',
              )}
            >
              <input
                type="radio"
                name="role"
                value={role}
                checked={selected}
                onChange={() => onChange(role)}
                className="sr-only"
              />
              <Icon className={cn('size-5', selected ? 'text-orange-700' : 'text-charcoal-500')} aria-hidden="true" />
              <span className={cn('font-medium', selected ? 'text-charcoal-900' : 'text-charcoal-700')}>{label}</span>
            </label>
          )
        })}
      </div>
      <p className="mt-2 text-xs text-charcoal-500">{ROLE_META[value].summary}</p>
    </fieldset>
  )
}

export default function RegisterPage() {
  const { register, isAuthenticated } = useAuth()
  const { meta } = useMeta()
  const [searchParams] = useSearchParams()
  const requestedRole = searchParams.get('role')
  const [role, setRole] = useState(SELF_REGISTER_ROLES.includes(requestedRole) ? requestedRole : ROLES.DONOR)
  const [form, setForm] = useState(EMPTY_FORM)
  const [errors, setErrors, clearError] = useFieldErrors()
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  if (isAuthenticated) {
    return <Navigate to="/app" replace />
  }

  const isOrganization = role === ROLES.ORGANIZATION
  const update = (field) => (event) => {
    setForm((current) => ({ ...current, [field]: event.target.value }))
    clearError(field)
  }

  async function handleSubmit(event) {
    event.preventDefault()
    const found = validate(form, role)
    setErrors(found)
    setFormError('')
    if (Object.keys(found).length > 0) return

    setSubmitting(true)
    try {
      await register({ ...form, role })
    } catch (error) {
      setFormError(getErrorMessage(error))
      setSubmitting(false)
    }
  }

  return (
    <AuthShell title="Create your account" subtitle="Join the winter relief network in under a minute.">
      <form onSubmit={handleSubmit} noValidate className="space-y-5">
        {formError && (
          <p role="alert" className="flex items-center gap-2 rounded-xl bg-red-50 px-4 py-3 text-sm text-red-800">
            <CircleX className="size-4 shrink-0" aria-hidden="true" />
            {formError}
          </p>
        )}

        <RoleSelector value={role} onChange={setRole} />

        <TextField
          label={isOrganization ? 'Your full name (contact person)' : 'Full name'}
          name="name"
          autoComplete="name"
          icon={User}
          value={form.name}
          onChange={update('name')}
          error={errors.name}
        />

        {isOrganization && (
          <div className="grid gap-5 sm:grid-cols-2">
            <TextField
              label="Organization name"
              name="organizationName"
              autoComplete="organization"
              icon={BuildingComplex}
              value={form.organizationName}
              onChange={update('organizationName')}
              error={errors.organizationName}
            />
            <SelectField
              label="City"
              name="city"
              placeholder={meta ? 'Select a city' : 'Loading cities…'}
              options={(meta?.cities ?? []).map((city) => ({ value: city.name, label: `${city.name}, ${city.state}` }))}
              value={form.city}
              onChange={update('city')}
              error={errors.city}
            />
          </div>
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
        <div className="grid gap-5 sm:grid-cols-2">
          <TextField
            label="Password"
            type="password"
            name="password"
            autoComplete="new-password"
            icon={Lock}
            value={form.password}
            onChange={update('password')}
            error={errors.password}
            hint={PASSWORD_HINT}
          />
          <TextField
            label="Confirm password"
            type="password"
            name="confirmPassword"
            autoComplete="new-password"
            icon={Lock}
            value={form.confirmPassword}
            onChange={update('confirmPassword')}
            error={errors.confirmPassword}
          />
        </div>

        {isOrganization && (
          <p className="flex gap-2 rounded-xl bg-frost-50 px-4 py-3 text-xs leading-relaxed text-frost-700">
            <Info className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
            An administrator verifies every organization before it can submit relief requests.
          </p>
        )}

        <Button type="submit" size="lg" className="w-full" disabled={submitting}>
          {submitting ? 'Creating account…' : 'Create account'}
        </Button>
      </form>

      <p className="mt-6 text-center text-sm text-charcoal-500">
        Already have an account?{' '}
        <Link to="/login" className="font-semibold text-orange-700 hover:text-orange-800">
          Log in
        </Link>
      </p>
    </AuthShell>
  )
}

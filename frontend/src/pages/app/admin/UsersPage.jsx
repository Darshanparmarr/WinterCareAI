import { useState } from 'react'
import ConfirmDialog from '../../../components/app/ConfirmDialog'
import Alert from '../../../components/ui/Alert'
import Badge from '../../../components/ui/Badge'
import Button from '../../../components/ui/Button'
import FilterTabs from '../../../components/ui/FilterTabs'
import PageHeader from '../../../components/ui/PageHeader'
import { Table, Td, Th } from '../../../components/ui/Table'
import { useApiResource } from '../../../hooks/useApiResource'
import { useAuth } from '../../../hooks/useAuth'
import { listOrganizations, listUsers, setUserActive, verifyOrganization } from '../../../services/adminService'
import { getErrorMessage } from '../../../utils/errors'
import { formatDate } from '../../../utils/format'
import { ROLE_META, ROLES } from '../../../utils/roles'

const ROLE_FILTERS = [{ value: 'all', label: 'Everyone' }, ...Object.values(ROLES).map((role) => ({ value: role, label: ROLE_META[role].label }))]

function OrganizationsSection({ onFeedback }) {
  const { data, error, loading, reload } = useApiResource(listOrganizations, 'organizations')
  const [busyId, setBusyId] = useState(null)
  const organizations = data ?? []
  const awaiting = organizations.filter((o) => !o.is_verified).length

  async function verify(organization) {
    setBusyId(organization.id)
    try {
      await verifyOrganization(organization.id)
      onFeedback({ tone: 'success', text: `${organization.name} is verified and can now submit relief requests.` })
      reload()
    } catch (err) {
      onFeedback({ tone: 'error', text: getErrorMessage(err) })
    } finally {
      setBusyId(null)
    }
  }

  return (
    <section aria-labelledby="orgs-heading" className="mt-8">
      <div className="flex items-baseline gap-3">
        <h2 id="orgs-heading" className="font-display text-xl font-semibold">
          Organizations
        </h2>
        {awaiting > 0 && <Badge tone="amber">{awaiting} awaiting verification</Badge>}
      </div>
      {error && <Alert tone="error" className="mt-4">{getErrorMessage(error)}</Alert>}
      {loading && !data ? (
        <p className="mt-4 text-sm text-charcoal-500">Loading organizations…</p>
      ) : (
        <Table caption="Organizations" className="mt-4">
          <thead>
            <tr>
              <Th>Organization</Th>
              <Th>Contact</Th>
              <Th>Registered</Th>
              <Th>Status</Th>
              <Th className="text-right">Action</Th>
            </tr>
          </thead>
          <tbody>
            {organizations.map((organization) => (
              <tr key={organization.id}>
                <Td>
                  <p className="font-semibold text-charcoal-900">{organization.name}</p>
                  <p className="text-xs text-charcoal-500">{organization.city}</p>
                </Td>
                <Td>
                  <p className="text-charcoal-900">{organization.owner.full_name}</p>
                  <p className="text-xs text-charcoal-500">{organization.owner.email}</p>
                </Td>
                <Td className="whitespace-nowrap">{formatDate(organization.created_at)}</Td>
                <Td>
                  {organization.is_verified ? (
                    <Badge tone="green">Verified</Badge>
                  ) : (
                    <Badge tone="amber">Awaiting verification</Badge>
                  )}
                </Td>
                <Td className="text-right">
                  {!organization.is_verified && (
                    <Button size="sm" onClick={() => verify(organization)} disabled={busyId === organization.id}>
                      {busyId === organization.id ? 'Verifying…' : 'Verify'}
                    </Button>
                  )}
                </Td>
              </tr>
            ))}
          </tbody>
        </Table>
      )}
    </section>
  )
}

function PeopleSection({ onFeedback }) {
  const { user: me } = useAuth()
  const { data, error, loading, reload } = useApiResource(listUsers, 'users')
  const [roleFilter, setRoleFilter] = useState('all')
  const [target, setTarget] = useState(null)

  const users = data ?? []
  const visible = roleFilter === 'all' ? users : users.filter((u) => u.role === roleFilter)
  const tabs = ROLE_FILTERS.map((tab) => ({
    ...tab,
    count: tab.value === 'all' ? users.length : users.filter((u) => u.role === tab.value).length,
  }))

  async function reactivate(person) {
    try {
      await setUserActive(person.id, true)
      onFeedback({ tone: 'success', text: `${person.full_name} can log in again.` })
      reload()
    } catch (err) {
      onFeedback({ tone: 'error', text: getErrorMessage(err) })
    }
  }

  return (
    <section aria-labelledby="people-heading" className="mt-12">
      <h2 id="people-heading" className="font-display text-xl font-semibold">
        People
      </h2>
      <div className="mt-4">
        <FilterTabs tabs={tabs} value={roleFilter} onChange={setRoleFilter} label="Filter people by role" />
      </div>
      {error && <Alert tone="error" className="mt-4">{getErrorMessage(error)}</Alert>}
      {loading && !data ? (
        <p className="mt-4 text-sm text-charcoal-500">Loading people…</p>
      ) : (
        <Table caption="People" className="mt-4">
          <thead>
            <tr>
              <Th>Name</Th>
              <Th>Role</Th>
              <Th>Joined</Th>
              <Th>Status</Th>
              <Th className="text-right">Action</Th>
            </tr>
          </thead>
          <tbody>
            {visible.map((person) => (
              <tr key={person.id}>
                <Td>
                  <p className="font-semibold text-charcoal-900">
                    {person.full_name}
                    {person.id === me.id && <span className="ml-2 text-xs font-normal text-charcoal-500">(you)</span>}
                  </p>
                  <p className="text-xs text-charcoal-500">{person.email}</p>
                </Td>
                <Td className="whitespace-nowrap">{ROLE_META[person.role].label}</Td>
                <Td className="whitespace-nowrap">{formatDate(person.created_at)}</Td>
                <Td>{person.is_active ? <Badge tone="green">Active</Badge> : <Badge tone="red">Deactivated</Badge>}</Td>
                <Td className="text-right">
                  {person.id !== me.id &&
                    (person.is_active ? (
                      <Button size="sm" variant="secondary" onClick={() => setTarget(person)}>
                        Deactivate
                      </Button>
                    ) : (
                      <Button size="sm" variant="secondary" onClick={() => reactivate(person)}>
                        Reactivate
                      </Button>
                    ))}
                </Td>
              </tr>
            ))}
          </tbody>
        </Table>
      )}

      <ConfirmDialog
        open={Boolean(target)}
        onClose={() => setTarget(null)}
        title={target ? `Deactivate ${target.full_name}?` : ''}
        message="They will be signed out and unable to log in until you reactivate the account."
        confirmLabel="Deactivate"
        onConfirm={async () => {
          await setUserActive(target.id, false)
          onFeedback({ tone: 'success', text: `${target.full_name} has been deactivated.` })
          reload()
        }}
      />
    </section>
  )
}

export default function UsersPage() {
  const [feedback, setFeedback] = useState(null)
  return (
    <>
      <PageHeader
        title="Users & organizations"
        description="Verify relief organizations before they can request donations, and manage who can access WinterCare AI."
      />
      {feedback && (
        <Alert tone={feedback.tone} className="mt-6" onDismiss={() => setFeedback(null)}>
          {feedback.text}
        </Alert>
      )}
      <OrganizationsSection onFeedback={setFeedback} />
      <PeopleSection onFeedback={setFeedback} />
    </>
  )
}

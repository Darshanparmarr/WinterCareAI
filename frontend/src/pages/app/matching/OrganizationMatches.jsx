import { Sparkles } from 'lucide-react'
import Alert from '../../../components/ui/Alert'
import EmptyState from '../../../components/ui/EmptyState'
import PageHeader from '../../../components/ui/PageHeader'
import { useApiResource } from '../../../hooks/useApiResource'
import { useAuth } from '../../../hooks/useAuth'
import { getMatchingOverview } from '../../../services/matchingService'
import { getErrorMessage } from '../../../utils/errors'
import MatchRequestCard from './MatchRequestCard'

/** /app/matching for organizations: what WinterCare AI recommends for their requests, read-only. */
export default function OrganizationMatches() {
  const { user } = useAuth()
  const { data, error, loading } = useApiResource(getMatchingOverview, 'organization-matches')
  const requests = data?.requests ?? []

  return (
    <>
      <PageHeader
        eyebrow={user.organization?.name}
        title="Matches"
        description="See which donations WinterCare AI recommends for your approved requests, and why. An administrator approves every allocation before a volunteer collects it."
      />
      <Alert tone="info" className="mt-6">
        Recommendations are suggestions. Donor details stay private; you will see the volunteer once one is assigned.
      </Alert>
      {error && <Alert tone="error" className="mt-4">{getErrorMessage(error)}</Alert>}

      {loading && !data ? (
        <p className="mt-6 text-sm text-charcoal-500">Loading matches…</p>
      ) : requests.length === 0 ? (
        <EmptyState
          className="mt-6"
          icon={Sparkles}
          title="No approved requests yet"
          description="Once an administrator approves one of your relief requests, its AI matches appear here."
        />
      ) : (
        <ol className="mt-6 space-y-6">
          {requests.map((request) => (
            <MatchRequestCard key={request.id} request={request} readOnly />
          ))}
        </ol>
      )}
    </>
  )
}

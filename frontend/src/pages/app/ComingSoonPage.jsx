import Button from '../../components/ui/Button'
import Card from '../../components/ui/Card'
import PageHeader from '../../components/ui/PageHeader'
import { useAuth } from '../../hooks/useAuth'
import { forRole } from '../../utils/navigation'

/**
 * Placeholder for workspace sections whose data views are built together with
 * their APIs (Phases 3-4). Each route is replaced by its real page as it lands.
 */
export default function ComingSoonPage({ section }) {
  const { user } = useAuth()
  const Icon = section.icon

  return (
    <>
      <PageHeader title={forRole(section.label, user.role)} description={forRole(section.description, user.role)} />
      <Card className="mt-8 flex flex-col items-center px-6 py-16 text-center">
        <span className="grid size-14 place-items-center rounded-2xl bg-frost-100 text-frost-700">
          <Icon className="size-7" aria-hidden="true" />
        </span>
        <h2 className="mt-5 font-display text-xl font-semibold text-charcoal-900">This workspace is on its way</h2>
        <p className="mt-2 max-w-md text-sm leading-relaxed text-charcoal-500">
          We’re connecting this section to live data. Check back soon.
        </p>
        <Button to="/app" variant="secondary" className="mt-6">
          Back to overview
        </Button>
      </Card>
    </>
  )
}

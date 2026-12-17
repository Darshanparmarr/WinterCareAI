import { ArrowRight } from 'lucide-react'
import { Link } from 'react-router'
import AppealsPanel from '../../components/appeals/AppealsPanel'
import PageHeader from '../../components/ui/PageHeader'
import WarmthMapPanel from '../../components/warmth/WarmthMapPanel'
import ColdWaveRadar from '../../components/weather/ColdWaveRadar'
import { useAuth } from '../../hooks/useAuth'
import { forRole, sectionsFor } from '../../utils/navigation'
import { ROLE_META, ROLES } from '../../utils/roles'

function greeting(date = new Date()) {
  const hour = date.getHours()
  if (hour < 12) return 'Good morning'
  if (hour < 17) return 'Good afternoon'
  return 'Good evening'
}

/**
 * Role-aware overview: greeting, tonight's warmth appeals, the Warmth Map and Cold-Wave Radar,
 * and shortcuts into each workspace section. Donors see the appeals first (with a way to answer
 * them); admins see the map first (with AI proposals and the what-if), then the watch's report;
 * organizations and volunteers see their shortcuts first.
 */
export default function DashboardPage() {
  const { user } = useAuth()
  const role = ROLE_META[user.role]
  const firstName = user.full_name.split(' ')[0]
  const isAdmin = user.role === ROLES.ADMIN
  const isDonor = user.role === ROLES.DONOR

  const shortcuts = (
    <section aria-labelledby="workspace-heading" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      <h2 id="workspace-heading" className="sr-only">
        Your workspace
      </h2>
      {sectionsFor(user.role).map((section) => {
        const Icon = section.icon
        return (
          <Link
            key={section.path}
            to={`/app/${section.path}`}
            className="group flex flex-col rounded-2xl border border-cream-300/70 bg-cream-50 p-6 transition hover:-translate-y-0.5 hover:border-orange-300 hover:shadow-md focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-orange-700"
          >
            <span className="grid size-10 place-items-center rounded-xl bg-amber-100 text-amber-800">
              <Icon className="size-5" aria-hidden="true" />
            </span>
            <h3 className="mt-4 font-semibold text-charcoal-900">{forRole(section.label, user.role)}</h3>
            <p className="mt-2 flex-1 text-sm leading-relaxed text-charcoal-500">
              {forRole(section.description, user.role)}
            </p>
            <span className="mt-5 inline-flex items-center gap-1.5 text-sm font-semibold text-orange-700">
              Open
              <ArrowRight className="size-4 transition-transform group-hover:translate-x-0.5" aria-hidden="true" />
            </span>
          </Link>
        )
      })}
    </section>
  )

  return (
    <>
      <PageHeader eyebrow={role.label} title={`${greeting()}, ${firstName}`} description={role.summary} />
      <div className="mt-8 space-y-8">
        {isDonor && <AppealsPanel isDonor />}
        {!isAdmin && shortcuts}
        <WarmthMapPanel isAdmin={isAdmin} />
        {isAdmin && <AppealsPanel isAdmin />}
        {!isAdmin && !isDonor && <AppealsPanel />}
        <ColdWaveRadar isAdmin={isAdmin} />
        {isAdmin && shortcuts}
      </div>
    </>
  )
}

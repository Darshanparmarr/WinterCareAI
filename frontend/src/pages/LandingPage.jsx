import {
  ArrowRight,
  BadgeCheck,
  BellRing,
  Boxes,
  CircleCheck,
  FileSpreadsheet,
  Gauge,
  GitMerge,
  HandHeart,
  Hourglass,
  MessageSquareText,
  ShieldCheck,
  Snowflake,
  Sparkles,
  Tags,
  TriangleExclamationPoint,
  Truck,
} from 'lucide-react'
import { Link } from 'react-router'
import { AppealGrid } from '../components/appeals/AppealsPanel'
import WinterHills from '../components/illustrations/WinterHills'
import MatchPreviewCard from '../components/landing/MatchPreviewCard'
import Badge from '../components/ui/Badge'
import Button from '../components/ui/Button'
import Card from '../components/ui/Card'
import SectionHeading from '../components/ui/SectionHeading'
import WarmthCounters from '../components/warmth/WarmthCounters'
import WarmthMap from '../components/warmth/WarmthMap'
import { SourceTag } from '../components/weather/ColdWaveTicker'
import { useApiResource } from '../hooks/useApiResource'
import { useAuth } from '../hooks/useAuth'
import { getPublicAppeals } from '../services/appealService'
import { getPublicWarmthMap } from '../services/warmthService'
import { appealState, runLabel } from '../utils/appeals'
import { formatDateTime } from '../utils/format'
import { ROLE_META, ROLES, SELF_REGISTER_ROLES } from '../utils/roles'

const HERO_POINTS = ['Explainable matches', 'Human approval on every allocation', 'No double allocation']

const SNOWFLAKES = [
  { top: '14%', left: '6%', size: 'size-5', opacity: 'opacity-40' },
  { top: '62%', left: '3%', size: 'size-3', opacity: 'opacity-30' },
  { top: '9%', left: '46%', size: 'size-3', opacity: 'opacity-30' },
  { top: '30%', left: '52%', size: 'size-4', opacity: 'opacity-25' },
  { top: '8%', left: '92%', size: 'size-4', opacity: 'opacity-35' },
]

const PROBLEMS = [
  {
    icon: FileSpreadsheet,
    title: 'Scattered records',
    text: 'Donations live in spreadsheets, chats and notebooks, so nobody has the full picture.',
  },
  {
    icon: TriangleExclamationPoint,
    title: 'Urgent needs get missed',
    text: 'Without a shared view of priority, critical requests wait behind routine ones.',
  },
  {
    icon: Boxes,
    title: 'Supply misses demand',
    text: 'Sweaters arrive where blankets were needed, while matching stock sits idle elsewhere.',
  },
  {
    icon: Hourglass,
    title: 'Slow, manual matching',
    text: 'Coordinators spend hours pairing donations with requests and re-checking quantities by hand.',
  },
]

const AI_MODULES = [
  {
    icon: Tags,
    title: 'Donation classification',
    text: 'Turns a plain-language description into structured items, quantities and condition.',
    example: '“10 warm blankets and 5 woollen sweaters, good condition” → Blankets ×10 · Sweaters ×5 · Good',
  },
  {
    icon: Gauge,
    title: 'Request priority analysis',
    text: 'Scores each request on need, current stock and reported urgency, explains the factors, and flags it for human review.',
    example: '40 blankets · 0 in stock · urgent → High priority, review required',
  },
  {
    icon: GitMerge,
    title: 'Intelligent matching',
    text: 'Ranks donations for each request by category, quantity, condition, distance and urgency - without ever allocating the same item twice.',
    example: 'Request: 20 blankets → Donation A (15) + Donation B (5 of 10)',
  },
  {
    icon: MessageSquareText,
    title: 'Explainable recommendations',
    text: 'Every match comes with a plain-language reason and the factors behind its score.',
    example: '“Same category, covers 75% of the need, closest pickup.”',
  },
]

const FLOW = [
  { icon: HandHeart, title: 'Donors pledge', text: 'Describe items in plain language; AI structures them.' },
  { icon: BadgeCheck, title: 'Admins verify', text: 'Donations and organizations are checked before anything is matched.' },
  { icon: Sparkles, title: 'AI recommends', text: 'Ranked, explained matches for every approved request.' },
  { icon: Truck, title: 'Volunteers deliver', text: 'Pickups and deliveries are tracked through to completion.' },
]

const ROLE_ORDER = [ROLES.DONOR, ROLES.VOLUNTEER, ROLES.ORGANIZATION, ROLES.ADMIN]

function Hero() {
  return (
    <section className="relative overflow-hidden">
      <div
        className="pointer-events-none absolute -top-40 right-[-10%] size-[36rem] rounded-full bg-amber-200/45 blur-3xl"
        aria-hidden="true"
      />
      {SNOWFLAKES.map((flake) => (
        <Snowflake
          key={`${flake.top}-${flake.left}`}
          className={`pointer-events-none absolute text-frost-400 ${flake.size} ${flake.opacity}`}
          style={{ top: flake.top, left: flake.left }}
          aria-hidden="true"
        />
      ))}

      <div className="relative mx-auto grid max-w-6xl items-center gap-14 px-5 pt-14 pb-40 sm:px-8 lg:grid-cols-[1.1fr_1fr] lg:pt-20 lg:pb-48">
        <div>
          <Badge tone="amber">
            <Sparkles className="size-3.5" aria-hidden="true" />
            AI-assisted winter relief
          </Badge>
          <h1 className="mt-5 font-display text-4xl leading-[1.08] font-semibold tracking-tight text-charcoal-900 sm:text-5xl lg:text-6xl">
            Warmth, matched to where it’s <span className="text-orange-700">needed most.</span>
          </h1>
          <p className="mt-6 max-w-xl text-lg leading-relaxed text-charcoal-500">
            WinterCare AI brings donors, volunteers and relief organizations onto one platform, and uses explainable AI
            to match every blanket, jacket and heater to the most urgent request - with a person approving every
            allocation.
          </p>
          <div className="mt-8 flex flex-col gap-3 sm:flex-row">
            <Button to="/register?role=donor" size="lg">
              Donate winter essentials
              <ArrowRight className="size-4" aria-hidden="true" />
            </Button>
            <Button to="/how-it-works" variant="secondary" size="lg">
              See how it works
            </Button>
          </div>
          <ul className="mt-8 flex flex-wrap gap-x-6 gap-y-2">
            {HERO_POINTS.map((point) => (
              <li key={point} className="flex items-center gap-2 text-sm text-charcoal-700">
                <CircleCheck className="size-4 text-emerald-700" aria-hidden="true" />
                {point}
              </li>
            ))}
          </ul>
        </div>

        <div className="relative flex justify-center lg:justify-end">
          <MatchPreviewCard className="relative z-10" />
        </div>
      </div>

      <WinterHills className="pointer-events-none absolute inset-x-0 bottom-0 h-44 w-full sm:h-56" />
    </section>
  )
}

/** The public Warmth Map: city totals and approved flows only, never names or addresses. */
function WarmthMapSection() {
  const { data, error } = useApiResource(getPublicWarmthMap, 'public-warmth-map')
  if (error) return null // the landing page stands without it

  return (
    <section aria-labelledby="warmth-map-title" className="mx-auto max-w-6xl px-5 pt-20 sm:px-8 lg:pt-24">
      <div className="max-w-2xl">
        <p className="text-sm font-semibold tracking-wide text-orange-700 uppercase">Live warmth map</p>
        <h2 id="warmth-map-title" className="mt-2 font-display text-3xl font-semibold tracking-tight text-charcoal-900 sm:text-4xl">
          See the cold coming, and warmth moving to meet it.
        </h2>
        <p className="mt-4 text-base leading-relaxed text-charcoal-500 sm:text-lg">
          Every city WinterCare covers, coloured by its cold-wave outlook and sized by what it still needs. Lines show
          donated items delivered and on their way.
        </p>
      </div>

      {data ? (
        <div className="mt-10 grid gap-6 lg:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)] lg:items-start">
          <Card className="p-4 sm:p-5">
            <WarmthMap data={data} />
          </Card>
          <div className="flex flex-col gap-4">
            <WarmthCounters totals={data.totals} />
            <div className="flex flex-wrap items-center gap-2 text-xs text-charcoal-500">
              <SourceTag outlook={data.weather} />
              {data.weather.attribution && (
                <a
                  href={data.weather.attribution.url}
                  target="_blank"
                  rel="noreferrer"
                  className="font-medium text-frost-700 underline-offset-2 hover:underline"
                >
                  {data.weather.attribution.text}
                </a>
              )}
            </div>
            <p className="flex items-start gap-2 text-sm leading-relaxed text-charcoal-500">
              <ShieldCheck className="mt-0.5 size-4 shrink-0 text-emerald-700" aria-hidden="true" />
              <span>
                City totals only: no names, addresses or individual requests. A line appears once an administrator has
                approved the allocation.
              </span>
            </p>
          </div>
        </div>
      ) : (
        <div className="mt-10 h-[28rem] animate-pulse rounded-2xl bg-cream-200/60" aria-hidden="true" />
      )}
    </section>
  )
}

/** Tonight's warmth appeals from the cold-wave watch: what cities in the cold's path still need. */
function AppealsSection() {
  const { user } = useAuth()
  const { data, error } = useApiResource(getPublicAppeals, 'public-appeals')
  if (error || !data?.run || data.appeals.length === 0) return null // nothing to ask for tonight

  function action(appeal) {
    if (user?.role === ROLES.DONOR) {
      return (
        <Button to="/app/donations" state={appealState(appeal)} size="sm" className="w-full">
          <HandHeart className="size-4" aria-hidden="true" />
          Donate for {appeal.city}
        </Button>
      )
    }
    if (user) return null
    return (
      <Button to="/register?role=donor" variant="secondary" size="sm" className="w-full">
        <HandHeart className="size-4 text-orange-700" aria-hidden="true" />
        Donate warmth
      </Button>
    )
  }

  return (
    <section aria-labelledby="appeals-title" className="mx-auto max-w-6xl px-5 pt-20 sm:px-8 lg:pt-24">
      <div className="max-w-2xl">
        <p className="flex items-center gap-1.5 text-sm font-semibold tracking-wide text-orange-700 uppercase">
          <BellRing className="size-4" aria-hidden="true" />
          Tonight&rsquo;s warmth appeals
        </p>
        <h2 id="appeals-title" className="mt-2 font-display text-3xl font-semibold tracking-tight text-charcoal-900 sm:text-4xl">
          Before the cold arrives, ask for what is still missing.
        </h2>
        <p className="mt-4 text-base leading-relaxed text-charcoal-500 sm:text-lg">
          Every evening at 18:00 IST, WinterCare&rsquo;s cold-wave watch reads the forecast with IMD&rsquo;s criteria, runs AI
          matching in memory, and asks donors, in English and Hindi, for whatever donated stock cannot cover.
        </p>
        <p className="mt-3 flex flex-wrap items-center gap-2 text-xs text-charcoal-500">
          {data.forecast_source === 'demo' && <Badge tone="amber">Demo scenario, not a real forecast</Badge>}
          <span>
            Watch ran {formatDateTime(data.run.ran_at)} · {runLabel(data.run)}
          </span>
        </p>
      </div>
      <div className="mt-10">
        <AppealGrid appeals={data.appeals} actionFor={action} forecastSource={data.forecast_source} />
      </div>
    </section>
  )
}

function ProblemSection() {
  return (
    <section className="mx-auto max-w-6xl px-5 py-20 sm:px-8 lg:py-24">
      <SectionHeading
        eyebrow="The problem"
        title="Winter relief still runs on spreadsheets and phone calls."
        description="Every winter, generous donations and urgent needs exist at the same time - but connecting them is slow, manual and error-prone."
      />
      <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {PROBLEMS.map(({ icon: Icon, title, text }) => (
          <Card key={title} className="p-6">
            <span className="grid size-10 place-items-center rounded-xl bg-cream-200 text-charcoal-700">
              <Icon className="size-5" aria-hidden="true" />
            </span>
            <h3 className="mt-4 font-semibold text-charcoal-900">{title}</h3>
            <p className="mt-2 text-sm leading-relaxed text-charcoal-500">{text}</p>
          </Card>
        ))}
      </div>
    </section>
  )
}

function AiSection() {
  return (
    <section className="relative overflow-hidden bg-charcoal-900">
      <div
        className="pointer-events-none absolute -bottom-48 -left-24 size-[32rem] rounded-full bg-orange-600/20 blur-3xl"
        aria-hidden="true"
      />
      <div className="relative mx-auto max-w-6xl px-5 py-20 sm:px-8 lg:py-24">
        <SectionHeading
          tone="light"
          eyebrow="The solution"
          title="Four AI modules. One decision-support system."
          description="WinterCare AI does the sorting, scoring and matching - then explains its reasoning so coordinators can decide quickly and confidently."
        />
        <div className="mt-12 grid gap-4 md:grid-cols-2">
          {AI_MODULES.map(({ icon: Icon, title, text, example }) => (
            <div key={title} className="rounded-2xl border border-white/10 bg-white/[0.04] p-6">
              <span className="grid size-10 place-items-center rounded-xl bg-amber-400/15 text-amber-300">
                <Icon className="size-5" aria-hidden="true" />
              </span>
              <h3 className="mt-4 font-semibold text-cream-50">{title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-cream-200/75">{text}</p>
              <p className="mt-4 rounded-xl bg-black/25 px-3 py-2 font-mono text-xs leading-relaxed text-amber-200/90">
                {example}
              </p>
            </div>
          ))}
        </div>
        <p className="mt-10 flex items-start gap-3 text-cream-100 sm:items-center">
          <ShieldCheck className="size-5 shrink-0 text-amber-400" aria-hidden="true" />
          <span>
            <strong className="font-semibold">AI recommends. People decide.</strong>{' '}
            <span className="text-cream-200/75">No allocation happens without an administrator’s approval.</span>
          </span>
        </p>
      </div>
    </section>
  )
}

function FlowSection() {
  return (
    <section className="mx-auto max-w-6xl px-5 py-20 sm:px-8 lg:py-24">
      <SectionHeading
        align="center"
        eyebrow="How it flows"
        title="From donation to doorstep"
        description="One shared workflow keeps donors, admins, volunteers and organizations on the same page."
      />
      <ol className="mt-14 grid gap-8 md:grid-cols-4 md:gap-6">
        {FLOW.map(({ icon: Icon, title, text }, index) => (
          <li key={title} className="relative text-center">
            {index < FLOW.length - 1 && (
              <span
                className="absolute top-7 left-[calc(50%+2.5rem)] hidden h-px w-[calc(100%-5rem)] border-t border-dashed border-cream-300 md:block"
                aria-hidden="true"
              />
            )}
            <span className="relative mx-auto grid size-14 place-items-center rounded-2xl bg-white text-orange-700 shadow-sm ring-1 ring-cream-300">
              <Icon className="size-6" aria-hidden="true" />
              <span className="absolute -top-2 -right-2 grid size-6 place-items-center rounded-full bg-charcoal-900 text-xs font-semibold text-cream-50">
                {index + 1}
              </span>
            </span>
            <h3 className="mt-5 font-semibold text-charcoal-900">{title}</h3>
            <p className="mx-auto mt-2 max-w-[16rem] text-sm leading-relaxed text-charcoal-500">{text}</p>
          </li>
        ))}
      </ol>
    </section>
  )
}

function RolesSection() {
  return (
    <section className="border-y border-cream-300/60 bg-cream-50">
      <div className="mx-auto max-w-6xl px-5 py-20 sm:px-8 lg:py-24">
        <SectionHeading
          eyebrow="Who it’s for"
          title="Built for everyone in the relief chain"
          description="Each role gets its own workspace, with permissions enforced by the platform."
        />
        <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {ROLE_ORDER.map((role) => {
            const { icon: Icon, label, summary } = ROLE_META[role]
            const canJoin = SELF_REGISTER_ROLES.includes(role)
            return (
              <Card key={role} className="flex flex-col bg-white p-6">
                <span className="grid size-10 place-items-center rounded-xl bg-amber-100 text-amber-800">
                  <Icon className="size-5" aria-hidden="true" />
                </span>
                <h3 className="mt-4 font-semibold text-charcoal-900">{label}</h3>
                <p className="mt-2 flex-1 text-sm leading-relaxed text-charcoal-500">{summary}</p>
                {canJoin ? (
                  <Link
                    to={`/register?role=${role}`}
                    className="mt-5 inline-flex items-center gap-1.5 text-sm font-semibold text-orange-700 hover:text-orange-800"
                  >
                    Join as {label.toLowerCase()}
                    <ArrowRight className="size-4" aria-hidden="true" />
                  </Link>
                ) : (
                  <p className="mt-5 text-sm text-charcoal-400">Accounts created by the platform</p>
                )}
              </Card>
            )
          })}
        </div>
      </div>
    </section>
  )
}

function CallToAction() {
  return (
    <section className="mx-auto max-w-6xl px-5 py-20 sm:px-8 lg:py-24">
      <div className="relative overflow-hidden rounded-3xl bg-orange-700 px-6 py-14 text-center sm:px-12">
        <div
          className="pointer-events-none absolute -top-24 left-1/2 size-[28rem] -translate-x-1/2 rounded-full bg-amber-400/35 blur-3xl"
          aria-hidden="true"
        />
        <Snowflake className="relative mx-auto size-8 text-amber-200" aria-hidden="true" />
        <h2 className="relative mt-4 font-display text-3xl font-semibold tracking-tight text-white sm:text-4xl">
          This winter, let no donation sit idle.
        </h2>
        <p className="relative mx-auto mt-4 max-w-xl text-orange-50">
          Join as a donor, volunteer or relief organization. It takes less than a minute.
        </p>
        <div className="relative mt-8 flex flex-col justify-center gap-3 sm:flex-row">
          <Button to="/register" variant="light" size="lg">
            Create an account
          </Button>
          <Button to="/login" variant="ghost" size="lg" className="text-white hover:bg-white/10 hover:text-white">
            Log in
          </Button>
        </div>
      </div>
    </section>
  )
}

export default function LandingPage() {
  return (
    <>
      <Hero />
      <WarmthMapSection />
      <AppealsSection />
      <ProblemSection />
      <AiSection />
      <FlowSection />
      <RolesSection />
      <CallToAction />
    </>
  )
}

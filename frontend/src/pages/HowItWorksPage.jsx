import {
  ArrowRight,
  BadgeCheck,
  Ban,
  ClipboardList,
  Gauge,
  HandHeart,
  Lock,
  MapPin,
  Scale,
  ShieldCheck,
  Tags,
  UserCheck,
} from 'lucide-react'
import MatchPreviewCard from '../components/landing/MatchPreviewCard'
import Button from '../components/ui/Button'
import Card from '../components/ui/Card'
import SectionHeading from '../components/ui/SectionHeading'
import { DONATION_EXITS, DONATION_FLOW, REQUEST_FLOW } from '../utils/workflow'

const FACTORS = [
  { icon: Tags, title: 'Category fit', text: 'Only donations of the requested item category are considered - blankets for blankets.' },
  { icon: Scale, title: 'Quantity coverage', text: 'How much of the remaining need a donation can cover from its available stock.' },
  { icon: BadgeCheck, title: 'Item condition', text: 'Items in better condition score higher; unusable items are never matched.' },
  { icon: MapPin, title: 'Proximity', text: 'Closer pickups score higher when location data is available, cutting delivery time.' },
  { icon: Gauge, title: 'Request urgency', text: 'Higher-priority requests are served first when stock is limited.' },
]

const GUARDRAILS = [
  { icon: Lock, text: 'Never allocates more than a donation’s available quantity.' },
  { icon: Ban, text: 'Never allocates the same item twice - allocated stock is reserved immediately.' },
  { icon: BadgeCheck, text: 'Only approved donations and verified organizations are eligible.' },
  { icon: UserCheck, text: 'Every recommendation needs an administrator’s approval. AI never authorizes distribution.' },
]

const EXAMPLE_STEPS = [
  { title: 'Filter', text: 'Donation C is excluded: sweaters do not fulfill a request for blankets.' },
  { title: 'Score', text: 'Donation A (15 blankets, good condition, 4 km away) ranks above Donation B (10 blankets, 9 km away).' },
  { title: 'Allocate', text: '15 blankets from A and 5 from B fulfill all 20. B keeps 5 blankets available for other requests.' },
  { title: 'Explain & approve', text: 'Each match carries its reasons. An administrator approves before any pickup is scheduled.' },
]

function Timeline({ icon: Icon, title, steps, footer }) {
  return (
    <Card className="p-6 sm:p-8">
      <div className="flex items-center gap-3">
        <span className="grid size-10 place-items-center rounded-xl bg-amber-100 text-amber-800">
          <Icon className="size-5" aria-hidden="true" />
        </span>
        <h3 className="font-display text-xl font-semibold text-charcoal-900">{title}</h3>
      </div>
      <ol className="mt-6">
        {steps.map((step, index) => (
          <li key={step.status} className="relative flex gap-4 pb-6 last:pb-0">
            {index < steps.length - 1 && (
              <span className="absolute top-8 left-[15px] h-[calc(100%-2rem)] w-px bg-cream-300" aria-hidden="true" />
            )}
            <span className="relative grid size-8 shrink-0 place-items-center rounded-full bg-charcoal-900 text-xs font-semibold text-cream-50">
              {index + 1}
            </span>
            <div className="pt-1">
              <p className="font-mono text-xs font-semibold tracking-wide text-orange-700">{step.status}</p>
              <p className="mt-1 text-sm leading-relaxed text-charcoal-500">{step.description}</p>
            </div>
          </li>
        ))}
      </ol>
      {footer}
    </Card>
  )
}

export default function HowItWorksPage() {
  return (
    <>
      <section className="border-b border-cream-300/60 bg-cream-50">
        <div className="mx-auto max-w-6xl px-5 py-16 sm:px-8 lg:py-20">
          <p className="text-sm font-semibold tracking-wide text-orange-700 uppercase">How it works</p>
          <h1 className="mt-2 max-w-3xl font-display text-4xl font-semibold tracking-tight text-charcoal-900 sm:text-5xl">
            From a donor’s description to a delivered blanket
          </h1>
          <p className="mt-5 max-w-2xl text-lg leading-relaxed text-charcoal-500">
            WinterCare AI tracks every donation and every relief request through a clear lifecycle, and uses
            transparent scoring to recommend which donations should go where. People stay in charge at every step.
          </p>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-5 py-20 sm:px-8">
        <SectionHeading
          eyebrow="Two journeys, one platform"
          title="Every item and every request has a status"
          description="Statuses only move forward when the real-world step has happened, so inventory and fulfillment are always accurate."
        />
        <div className="mt-10 grid gap-6 lg:grid-cols-2">
          <Timeline
            icon={HandHeart}
            title="Donation journey"
            steps={DONATION_FLOW}
            footer={
              <div className="mt-6 rounded-xl bg-cream-100 p-4 text-sm text-charcoal-500">
                {DONATION_EXITS.map((exit) => (
                  <p key={exit.status} className="mt-1 first:mt-0">
                    <span className="font-mono text-xs font-semibold text-charcoal-700">{exit.status}</span> -{' '}
                    {exit.description}
                  </p>
                ))}
              </div>
            }
          />
          <Timeline icon={ClipboardList} title="Request journey" steps={REQUEST_FLOW} />
        </div>
      </section>

      <section className="bg-charcoal-900">
        <div className="mx-auto max-w-6xl px-5 py-20 sm:px-8">
          <SectionHeading
            tone="light"
            eyebrow="How the AI decides"
            title="Transparent factors, firm guardrails"
            description="Each candidate donation is scored on five factors. The score and its reasons are shown to the coordinator - nothing is hidden in a black box."
          />
          <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            {FACTORS.map(({ icon: Icon, title, text }) => (
              <div key={title} className="rounded-2xl border border-white/10 bg-white/[0.04] p-5">
                <Icon className="size-5 text-amber-300" aria-hidden="true" />
                <h3 className="mt-3 font-semibold text-cream-50">{title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-cream-200/75">{text}</p>
              </div>
            ))}
          </div>

          <div className="mt-8 rounded-2xl border border-amber-400/25 bg-amber-400/[0.06] p-6">
            <h3 className="flex items-center gap-2 font-semibold text-amber-200">
              <ShieldCheck className="size-5" aria-hidden="true" />
              Guardrails built into the matching engine
            </h3>
            <ul className="mt-4 grid gap-3 sm:grid-cols-2">
              {GUARDRAILS.map(({ icon: Icon, text }) => (
                <li key={text} className="flex gap-3 text-sm leading-relaxed text-cream-100">
                  <Icon className="mt-0.5 size-4 shrink-0 text-amber-300" aria-hidden="true" />
                  {text}
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      <section className="mx-auto grid max-w-6xl items-center gap-12 px-5 py-20 sm:px-8 lg:grid-cols-2">
        <div>
          <SectionHeading
            eyebrow="Worked example"
            title="A request for 20 blankets"
            description="Three approved donations are available: A has 15 blankets, B has 10 blankets and C has 5 woollen sweaters."
          />
          <ol className="mt-8 space-y-5">
            {EXAMPLE_STEPS.map((step, index) => (
              <li key={step.title} className="flex gap-4">
                <span className="grid size-8 shrink-0 place-items-center rounded-full bg-amber-100 text-sm font-semibold text-amber-900">
                  {index + 1}
                </span>
                <div>
                  <p className="font-semibold text-charcoal-900">{step.title}</p>
                  <p className="mt-1 text-sm leading-relaxed text-charcoal-500">{step.text}</p>
                </div>
              </li>
            ))}
          </ol>
        </div>
        <div className="flex justify-center lg:justify-end">
          <MatchPreviewCard />
        </div>
      </section>

      <section className="border-t border-cream-300/60 bg-cream-50">
        <div className="mx-auto flex max-w-6xl flex-col items-start justify-between gap-6 px-5 py-14 sm:px-8 md:flex-row md:items-center">
          <div className="max-w-2xl">
            <h2 className="font-display text-2xl font-semibold text-charcoal-900">About WinterCare AI</h2>
            <p className="mt-3 text-sm leading-relaxed text-charcoal-500">
              WinterCare AI is a decision-support platform built for Winter Hacks 2026. It is designed to help relief
              coordinators move winter essentials faster and more fairly - while keeping every final decision with a
              person.
            </p>
          </div>
          <Button to="/register" size="lg">
            Get started
            <ArrowRight className="size-4" aria-hidden="true" />
          </Button>
        </div>
      </section>
    </>
  )
}

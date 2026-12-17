import { ArrowDown, ArrowLeft, CircleCheck, Snowflake, Sparkles } from 'lucide-react'
import { Link } from 'react-router'
import Logo from '../brand/Logo'

const CLASSIFIED = [
  { item: 'Blankets', quantity: 10, condition: 'Good' },
  { item: 'Sweaters', quantity: 5, condition: 'Good' },
]

const POINTS = ['Every match explained', 'Every allocation approved by a person', 'Every delivery tracked']

/** Decorative right-hand panel: previews AI donation classification. */
function ClassificationPreview() {
  return (
    <aside className="relative hidden overflow-hidden bg-charcoal-900 lg:flex lg:flex-col lg:justify-center lg:px-14 xl:px-20">
      <div className="pointer-events-none absolute -top-32 -right-32 size-[30rem] rounded-full bg-orange-600/25 blur-3xl" aria-hidden="true" />
      <div className="pointer-events-none absolute -bottom-40 -left-20 size-[26rem] rounded-full bg-amber-400/10 blur-3xl" aria-hidden="true" />
      <Snowflake className="pointer-events-none absolute top-16 right-20 size-10 text-white/10" aria-hidden="true" />

      <div className="relative max-w-md">
        <p className="inline-flex items-center gap-1.5 rounded-full bg-amber-400/15 px-3 py-1 text-xs font-medium text-amber-300">
          <Sparkles className="size-3.5" aria-hidden="true" />
          AI donation classification
        </p>
        <h2 className="mt-5 font-display text-3xl leading-tight font-semibold text-cream-50">
          Describe it in your own words. We’ll handle the rest.
        </h2>

        <div className="mt-8 rounded-2xl border border-white/10 bg-white/[0.05] p-5" aria-hidden="true">
          <p className="rounded-xl bg-white/10 px-4 py-3 text-sm leading-relaxed text-cream-100">
            “I have 10 warm blankets and 5 woollen sweaters in good condition.”
          </p>
          <ArrowDown className="mx-auto my-3 size-4 text-amber-300" />
          <div className="overflow-hidden rounded-xl bg-cream-50">
            <div className="grid grid-cols-3 border-b border-cream-300 px-4 py-2 text-xs font-medium text-charcoal-500">
              <span>Item</span>
              <span className="text-center">Qty</span>
              <span className="text-right">Condition</span>
            </div>
            {CLASSIFIED.map((row) => (
              <div key={row.item} className="grid grid-cols-3 px-4 py-2.5 text-sm text-charcoal-900">
                <span className="font-medium">{row.item}</span>
                <span className="text-center tabular-nums">{row.quantity}</span>
                <span className="text-right">{row.condition}</span>
              </div>
            ))}
          </div>
          <p className="mt-3 text-right text-xs text-cream-200/50">Illustrative example</p>
        </div>

        <ul className="mt-8 space-y-2.5">
          {POINTS.map((point) => (
            <li key={point} className="flex items-center gap-2.5 text-sm text-cream-200/85">
              <CircleCheck className="size-4 text-amber-400" aria-hidden="true" />
              {point}
            </li>
          ))}
        </ul>
      </div>
    </aside>
  )
}

/** Split-screen layout shared by the login and registration pages. */
export default function AuthShell({ title, subtitle, children }) {
  return (
    <div className="grid min-h-screen lg:grid-cols-[1fr_1.05fr]">
      <div className="flex flex-col px-5 py-6 sm:px-10">
        <div className="flex items-center justify-between gap-4">
          <Logo />
          <Link to="/" className="inline-flex items-center gap-1.5 text-sm text-charcoal-500 hover:text-charcoal-900">
            <ArrowLeft className="size-4" aria-hidden="true" />
            Home
          </Link>
        </div>

        <main id="main" className="mx-auto flex w-full max-w-md flex-1 flex-col justify-center py-12">
          <h1 className="font-display text-3xl font-semibold tracking-tight text-charcoal-900">{title}</h1>
          <p className="mt-2 text-charcoal-500">{subtitle}</p>
          <div className="mt-8">{children}</div>
        </main>
      </div>

      <ClassificationPreview />
    </div>
  )
}

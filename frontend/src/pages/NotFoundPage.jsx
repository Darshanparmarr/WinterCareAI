import { Snowflake } from 'lucide-react'
import Button from '../components/ui/Button'

export default function NotFoundPage() {
  return (
    <section className="mx-auto flex max-w-xl flex-col items-center px-5 py-28 text-center">
      <Snowflake className="size-10 text-frost-400" aria-hidden="true" />
      <p className="mt-6 font-mono text-sm font-semibold text-orange-700">404</p>
      <h1 className="mt-2 font-display text-4xl font-semibold tracking-tight text-charcoal-900">
        This path is snowed under
      </h1>
      <p className="mt-4 text-charcoal-500">The page you’re looking for doesn’t exist or has moved.</p>
      <div className="mt-8 flex gap-3">
        <Button to="/">Go home</Button>
        <Button to="/how-it-works" variant="secondary">
          How it works
        </Button>
      </div>
    </section>
  )
}

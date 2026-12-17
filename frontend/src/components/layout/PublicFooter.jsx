import { Link } from 'react-router'
import Logo from '../brand/Logo'

const COLUMNS = [
  {
    title: 'Platform',
    links: [
      { to: '/how-it-works', label: 'How it works' },
      { to: '/login', label: 'Log in' },
      { to: '/register', label: 'Create an account' },
    ],
  },
  {
    title: 'Get involved',
    links: [
      { to: '/register?role=donor', label: 'Donate winter essentials' },
      { to: '/register?role=volunteer', label: 'Volunteer for deliveries' },
      { to: '/register?role=organization', label: 'Register an organization' },
    ],
  },
]

export default function PublicFooter() {
  return (
    <footer className="border-t border-cream-300/60 bg-cream-50">
      <div className="mx-auto grid max-w-6xl gap-10 px-5 py-12 sm:px-8 md:grid-cols-[1.6fr_1fr_1fr]">
        <div>
          <Logo />
          <p className="mt-4 max-w-sm text-sm leading-relaxed text-charcoal-500">
            Smart winter relief, donation and resource coordination - with a person approving every AI
            recommendation before anything moves.
          </p>
        </div>

        {COLUMNS.map((column) => (
          <div key={column.title}>
            <h2 className="text-sm font-semibold text-charcoal-900">{column.title}</h2>
            <ul className="mt-3 space-y-2">
              {column.links.map((link) => (
                <li key={link.to}>
                  <Link to={link.to} className="text-sm text-charcoal-500 transition-colors hover:text-orange-700">
                    {link.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>

      <div className="border-t border-cream-300/60">
        <p className="mx-auto max-w-6xl px-5 py-5 text-xs text-charcoal-500 sm:px-8">
          © 2026 WinterCare AI · Built for Winter Hacks 2026
        </p>
      </div>
    </footer>
  )
}

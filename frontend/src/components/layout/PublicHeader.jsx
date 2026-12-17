import { Menu, X } from 'lucide-react'
import { useState } from 'react'
import { NavLink } from 'react-router'
import { useAuth } from '../../hooks/useAuth'
import { cn } from '../../utils/cn'
import Logo from '../brand/Logo'
import Button from '../ui/Button'

const LINKS = [
  { to: '/', label: 'Home', end: true },
  { to: '/how-it-works', label: 'How it works' },
]

function navLinkClass({ isActive }) {
  return cn(
    'rounded-lg px-3 py-2 text-sm font-medium transition-colors',
    isActive ? 'bg-cream-200 text-charcoal-900' : 'text-charcoal-500 hover:text-charcoal-900',
  )
}

export default function PublicHeader() {
  const { isAuthenticated } = useAuth()
  const [menuOpen, setMenuOpen] = useState(false)
  const closeMenu = () => setMenuOpen(false)

  const actions = isAuthenticated ? (
    <Button to="/app" variant="dark" size="sm" onClick={closeMenu}>
      Open dashboard
    </Button>
  ) : (
    <>
      <Button to="/login" variant="ghost" size="sm" onClick={closeMenu}>
        Log in
      </Button>
      <Button to="/register" size="sm" onClick={closeMenu}>
        Get started
      </Button>
    </>
  )

  return (
    <header className="sticky top-0 z-40 border-b border-cream-300/60 bg-cream-100/85 backdrop-blur-md">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:top-3 focus:left-3 focus:z-50 focus:rounded-lg focus:bg-charcoal-900 focus:px-4 focus:py-2 focus:text-cream-50"
      >
        Skip to content
      </a>

      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-4 px-5 sm:px-8">
        <Logo />

        <nav aria-label="Main" className="hidden items-center gap-1 md:flex">
          {LINKS.map((link) => (
            <NavLink key={link.to} to={link.to} end={link.end} className={navLinkClass}>
              {link.label}
            </NavLink>
          ))}
        </nav>

        <div className="hidden items-center gap-2 md:flex">{actions}</div>

        <button
          type="button"
          className="grid size-10 place-items-center rounded-lg text-charcoal-700 hover:bg-cream-200 md:hidden"
          aria-expanded={menuOpen}
          aria-controls="mobile-menu"
          aria-label={menuOpen ? 'Close menu' : 'Open menu'}
          onClick={() => setMenuOpen((open) => !open)}
        >
          {menuOpen ? <X className="size-5" /> : <Menu className="size-5" />}
        </button>
      </div>

      {menuOpen && (
        <div id="mobile-menu" className="border-t border-cream-300/60 px-5 pb-5 md:hidden">
          <nav aria-label="Mobile" className="flex flex-col gap-1 py-3">
            {LINKS.map((link) => (
              <NavLink key={link.to} to={link.to} end={link.end} className={navLinkClass} onClick={closeMenu}>
                {link.label}
              </NavLink>
            ))}
          </nav>
          <div className="grid gap-2">{actions}</div>
        </div>
      )}
    </header>
  )
}

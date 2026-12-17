import { LayoutDashboard, LogOut, Menu, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router'
import Logo from '../components/brand/Logo'
import ScrollToTop from '../components/layout/ScrollToTop'
import { useAuth } from '../hooks/useAuth'
import { cn } from '../utils/cn'
import { forRole, sectionsFor } from '../utils/navigation'
import { ROLE_META } from '../utils/roles'

function initials(name = '') {
  return name
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join('')
}

function SidebarLink({ to, end, icon: Icon, label, onClick }) {
  return (
    <NavLink
      to={to}
      end={end}
      onClick={onClick}
      className={({ isActive }) =>
        cn(
          'group flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors',
          isActive ? 'bg-white/10 text-white' : 'text-cream-200/75 hover:bg-white/5 hover:text-white',
        )
      }
    >
      {({ isActive }) => (
        <>
          <Icon
            className={cn('size-4.5', isActive ? 'text-amber-400' : 'text-cream-200/55 group-hover:text-cream-200')}
            aria-hidden="true"
          />
          {label}
        </>
      )}
    </NavLink>
  )
}

function SidebarContent({ user, onNavigate, onLogout }) {
  const role = ROLE_META[user.role]
  const RoleIcon = role.icon
  const displayName = user.organizationName ?? user.name

  return (
    <div className="flex h-full flex-col">
      <div className="flex h-16 items-center px-5">
        <Logo to="/app" tone="light" />
      </div>

      <div className="px-5 pb-5">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-400/15 px-2.5 py-1 text-xs font-medium text-amber-300">
          <RoleIcon className="size-3.5" aria-hidden="true" />
          {role.label}
        </span>
      </div>

      <nav aria-label="Workspace" className="flex-1 space-y-1 overflow-y-auto px-3">
        <SidebarLink to="/app" end icon={LayoutDashboard} label="Overview" onClick={onNavigate} />
        {sectionsFor(user.role).map((section) => (
          <SidebarLink
            key={section.path}
            to={`/app/${section.path}`}
            icon={section.icon}
            label={forRole(section.label, user.role)}
            onClick={onNavigate}
          />
        ))}
      </nav>

      <div className="border-t border-white/10 p-3">
        <div className="flex items-center gap-3 px-2 py-2">
          <span className="grid size-9 shrink-0 place-items-center rounded-full bg-cream-200 text-sm font-semibold text-charcoal-900">
            {initials(displayName)}
          </span>
          <div className="min-w-0">
            <p className="truncate text-sm font-medium text-cream-50">{displayName}</p>
            <p className="truncate text-xs text-cream-200/60">{user.email}</p>
          </div>
        </div>
        <button
          type="button"
          onClick={onLogout}
          className="mt-1 flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm text-cream-200/75 transition-colors hover:bg-white/5 hover:text-white"
        >
          <LogOut className="size-4" aria-hidden="true" />
          Log out
        </button>
      </div>
    </div>
  )
}

/** Signed-in application shell: role-based sidebar (drawer on mobile) + page content. */
export default function AppLayout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [drawerOpen, setDrawerOpen] = useState(false)
  const closeDrawer = () => setDrawerOpen(false)

  useEffect(() => {
    if (!drawerOpen) return undefined
    const onKeyDown = (event) => {
      if (event.key === 'Escape') setDrawerOpen(false)
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [drawerOpen])

  // After logout the route guard sends the user to /login; navigating there explicitly
  // keeps a single destination (and makes switching demo accounts quick).
  const handleLogout = () => {
    logout()
    navigate('/login', { replace: true })
  }

  return (
    <div className="min-h-screen bg-cream-100">
      <ScrollToTop />

      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 bg-charcoal-900 lg:block">
        <SidebarContent user={user} onLogout={handleLogout} />
      </aside>

      {drawerOpen && (
        <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true" aria-label="Navigation">
          <div className="absolute inset-0 bg-charcoal-900/50" onClick={closeDrawer} />
          <aside className="relative h-full w-72 max-w-[85%] bg-charcoal-900 shadow-xl">
            <button
              type="button"
              onClick={closeDrawer}
              className="absolute top-3 right-3 grid size-10 place-items-center rounded-lg text-cream-200 hover:bg-white/10"
              aria-label="Close navigation"
            >
              <X className="size-5" />
            </button>
            <SidebarContent user={user} onNavigate={closeDrawer} onLogout={handleLogout} />
          </aside>
        </div>
      )}

      <div className="lg:pl-64">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-cream-300/60 bg-cream-100/90 px-4 backdrop-blur lg:hidden">
          <button
            type="button"
            onClick={() => setDrawerOpen(true)}
            className="grid size-10 place-items-center rounded-lg text-charcoal-700 hover:bg-cream-200"
            aria-label="Open navigation"
          >
            <Menu className="size-5" />
          </button>
          <Logo to="/app" />
          <span className="size-10" aria-hidden="true" />
        </header>

        <main id="main" className="mx-auto max-w-6xl px-5 py-8 sm:px-8 lg:py-10">
          <Outlet />
        </main>
      </div>
    </div>
  )
}

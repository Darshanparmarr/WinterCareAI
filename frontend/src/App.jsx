import { Route, Routes } from 'react-router'
import RequireAuth from './components/RequireAuth'
import AppLayout from './layouts/AppLayout'
import PublicLayout from './layouts/PublicLayout'
import InventoryPage from './pages/app/admin/InventoryPage'
import UsersPage from './pages/app/admin/UsersPage'
import ComingSoonPage from './pages/app/ComingSoonPage'
import DashboardPage from './pages/app/DashboardPage'
import DonationsPage from './pages/app/donations/DonationsPage'
import RequestsPage from './pages/app/requests/RequestsPage'
import HowItWorksPage from './pages/HowItWorksPage'
import LandingPage from './pages/LandingPage'
import LoginPage from './pages/LoginPage'
import NotFoundPage from './pages/NotFoundPage'
import RegisterPage from './pages/RegisterPage'
import { APP_SECTIONS } from './utils/navigation'

// Sections with a real page; the rest show ComingSoonPage until their phase lands.
const SECTION_PAGES = {
  donations: DonationsPage,
  requests: RequestsPage,
  users: UsersPage,
  inventory: InventoryPage,
}

function sectionElement(section) {
  const Page = SECTION_PAGES[section.path]
  return Page ? <Page /> : <ComingSoonPage section={section} />
}

export default function App() {
  return (
    <Routes>
      {/* Public marketing pages */}
      <Route element={<PublicLayout />}>
        <Route index element={<LandingPage />} />
        <Route path="how-it-works" element={<HowItWorksPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>

      {/* Authentication */}
      <Route path="login" element={<LoginPage />} />
      <Route path="register" element={<RegisterPage />} />

      {/* Signed-in workspace; each section is limited to the roles in APP_SECTIONS */}
      <Route
        path="app"
        element={
          <RequireAuth>
            <AppLayout />
          </RequireAuth>
        }
      >
        <Route index element={<DashboardPage />} />
        {APP_SECTIONS.map((section) => (
          <Route
            key={section.path}
            path={section.path}
            element={
              <RequireAuth roles={section.roles}>{sectionElement(section)}</RequireAuth>
            }
          />
        ))}
      </Route>
    </Routes>
  )
}

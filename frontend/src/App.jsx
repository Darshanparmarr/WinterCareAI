import { Route, Routes } from 'react-router'
import RequireAuth from './components/RequireAuth'
import AppLayout from './layouts/AppLayout'
import PublicLayout from './layouts/PublicLayout'
import InventoryPage from './pages/app/admin/InventoryPage'
import UsersPage from './pages/app/admin/UsersPage'
import DashboardPage from './pages/app/DashboardPage'
import DistributionPage from './pages/app/distribution/DistributionPage'
import DonationsPage from './pages/app/donations/DonationsPage'
import MatchingPage from './pages/app/matching/MatchingPage'
import RequestsPage from './pages/app/requests/RequestsPage'
import TasksPage from './pages/app/tasks/TasksPage'
import HowItWorksPage from './pages/HowItWorksPage'
import LandingPage from './pages/LandingPage'
import LoginPage from './pages/LoginPage'
import NotFoundPage from './pages/NotFoundPage'
import RegisterPage from './pages/RegisterPage'
import { APP_SECTIONS } from './utils/navigation'

// The page for each section in APP_SECTIONS (role-specific pages switch inside).
const SECTION_PAGES = {
  donations: DonationsPage,
  requests: RequestsPage,
  matching: MatchingPage,
  tasks: TasksPage,
  distribution: DistributionPage,
  inventory: InventoryPage,
  users: UsersPage,
}

function sectionElement(section) {
  const Page = SECTION_PAGES[section.path]
  return <Page />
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

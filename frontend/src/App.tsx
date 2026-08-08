import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import AuthGuard from './components/AuthGuard'
import Layout from './components/Layout'
import AnalyticsPage from './pages/Analytics'
import EventsPage from './pages/Events'
import EmbedSetPage from './pages/EmbedSet'
import PublicSetLandingPage from './pages/PublicSetLanding'
import BillingPage from './pages/Billing'
import CrateDetail from './pages/CrateDetail'
import Crates from './pages/Crates'
import Dashboard from './pages/Dashboard'
import ExportPage from './pages/Export'
import { GigModePage, SharedGigModePage } from './pages/GigMode'
import ImportJobs from './pages/ImportJobs'
import InviteAcceptPage from './pages/InviteAccept'
import Login from './pages/Login'
import Notifications from './pages/Notifications'
import Onboarding from './pages/Onboarding'
import ProfilePage from './pages/Profile'
import PublicProfilePage from './pages/PublicProfile'
import SetDetail from './pages/SetDetail'
import Sets from './pages/Sets'
import SharedSet from './pages/SharedSet'
import SpotifyCallback from './pages/SpotifyCallback'
import Sources from './pages/Sources'
import TeamPage from './pages/Team'
import TrackDetail from './pages/TrackDetail'
import Tracks from './pages/Tracks'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5000,
      retry: 1,
    },
  },
})

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/shared/:token" element={<SharedSet />} />
          <Route path="/shared/:token/gig" element={<SharedGigModePage />} />
          <Route path="/dj/:slug/set/:token" element={<PublicSetLandingPage />} />
          <Route path="/embed/set/:token" element={<EmbedSetPage />} />
          <Route path="/dj/:slug" element={<PublicProfilePage />} />
          <Route path="/sources/spotify/callback" element={<SpotifyCallback />} />
          <Route path="/invite/:token" element={<InviteAcceptPage />} />
          <Route path="/login" element={<Login />} />
          <Route element={<AuthGuard />}>
            <Route element={<Layout />}>
              <Route index element={<Dashboard />} />
              <Route path="onboarding" element={<Onboarding />} />
              <Route path="tracks" element={<Tracks />} />
              <Route path="tracks/:id" element={<TrackDetail />} />
              <Route path="crates" element={<Crates />} />
              <Route path="crates/:id" element={<CrateDetail />} />
              <Route path="sets" element={<Sets />} />
              <Route path="sets/:id" element={<SetDetail />} />
              <Route path="sets/:id/gig" element={<GigModePage />} />
              <Route path="sources" element={<Sources />} />
              <Route path="imports" element={<ImportJobs />} />
              <Route path="export" element={<ExportPage />} />
              <Route path="billing" element={<BillingPage />} />
              <Route path="profile" element={<ProfilePage />} />
              <Route path="team" element={<TeamPage />} />
              <Route path="analytics" element={<AnalyticsPage />} />
              <Route path="events" element={<Navigate to="/gigs" replace />} />
              <Route path="gigs" element={<EventsPage />} />
              <Route path="notifications" element={<Notifications />} />
            </Route>
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  )
}

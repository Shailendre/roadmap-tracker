import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useMemo, useState } from 'react'
import { BrowserRouter, Route, Routes, useNavigate, useParams } from 'react-router-dom'
import { ApiProvider } from './api/ApiProvider'
import { AuthProvider } from './auth/AuthProvider'
import { MeGate } from './auth/MeGate'
import { RequireAuth } from './auth/RequireAuth'
import { supabaseAuth } from './auth/supabaseAuth'
import type { AuthClient } from './auth/types'
import { readConfig } from './config'
import { AppShell } from './layout/AppShell'
import { Placeholder } from './routes/Placeholder'
import { Settings } from './routes/Settings'
import { Breakdown } from './routes/setup/Breakdown'
import { Estimate } from './routes/setup/Estimate'
import { Instructor } from './routes/setup/Instructor'
import { Policy } from './routes/setup/Policy'
import { Review } from './routes/setup/Review'
import { RoadmapStep } from './routes/setup/RoadmapStep'
import { Slots } from './routes/setup/Slots'
import { Week } from './routes/setup/Week'
import { Today } from './routes/Today'
import { ToastProvider } from './ui/Toaster'

const newQueryClient = () =>
  new QueryClient({ defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: true } } })

function SetupWeek() {
  const navigate = useNavigate()
  return <Week onDone={() => navigate('/setup/slots')} />
}

function SetupBreakdown() {
  const { id } = useParams()
  return <Breakdown key={id} roadmapId={id!} />
}

function SetupEstimate() {
  const { id } = useParams()
  return <Estimate key={id} roadmapId={id!} />
}

function SetupInstructor() {
  const { id } = useParams()
  return <Instructor key={id} roadmapId={id!} />
}

function SetupReview() {
  const { id } = useParams()
  return <Review key={id} roadmapId={id!} />
}

function SetupPolicy() {
  const { id } = useParams()
  return <Policy key={id} roadmapId={id!} />
}

export default function App({
  authClient,
  fetch,
}: {
  authClient?: AuthClient
  /** Tests only: stand-in for the network. */
  fetch?: (req: Request) => Promise<Response>
}) {
  const [queryClient] = useState(newQueryClient)
  const config = readConfig()
  const url = config?.supabaseUrl
  const key = config?.supabaseAnonKey
  const auth = useMemo(
    () => authClient ?? (url && key ? supabaseAuth(url, key) : null),
    [authClient, url, key],
  )
  if (!auth) {
    return (
      <main className="login">
        <h1>Setup needed</h1>
        <p>Set VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY, then rebuild.</p>
      </main>
    )
  }
  return (
    <ToastProvider>
      <AuthProvider client={auth}>
        <RequireAuth>
          <ApiProvider fetch={fetch}>
            <QueryClientProvider client={queryClient}>
              <MeGate>
                <BrowserRouter>
                  <AppShell>
                    <Routes>
                      <Route path="/" element={<Today />} />
                      <Route path="/setup" element={<SetupWeek />} />
                      <Route path="/setup/slots" element={<Slots />} />
                      <Route path="/setup/roadmap" element={<RoadmapStep />} />
                      <Route path="/setup/roadmap/:id" element={<RoadmapStep />} />
                      <Route path="/setup/breakdown/:id" element={<SetupBreakdown />} />
                      <Route path="/setup/policy/:id" element={<SetupPolicy />} />
                      <Route path="/setup/estimate/:id" element={<SetupEstimate />} />
                      <Route path="/setup/instructor/:id" element={<SetupInstructor />} />
                      <Route path="/setup/review/:id" element={<SetupReview />} />
                      <Route path="/journal" element={<Placeholder title="Journal" />} />
                      <Route path="/roadmaps" element={<Placeholder title="Roadmaps" />} />
                      <Route path="/settings" element={<Settings />} />
                    </Routes>
                  </AppShell>
                </BrowserRouter>
              </MeGate>
            </QueryClientProvider>
          </ApiProvider>
        </RequireAuth>
      </AuthProvider>
    </ToastProvider>
  )
}

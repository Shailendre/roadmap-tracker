import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useMemo } from 'react'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { ApiProvider } from './api/ApiProvider'
import { AuthProvider } from './auth/AuthProvider'
import { RequireAuth } from './auth/RequireAuth'
import { supabaseAuth } from './auth/supabaseAuth'
import type { AuthClient } from './auth/types'
import { readConfig } from './config'
import { AppShell } from './layout/AppShell'
import { Placeholder } from './routes/Placeholder'
import { Settings } from './routes/Settings'
import { ToastProvider } from './ui/Toaster'

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: true } },
})

export default function App({ authClient }: { authClient?: AuthClient }) {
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
          <ApiProvider>
            <QueryClientProvider client={queryClient}>
              <BrowserRouter>
                <AppShell>
                  <Routes>
                    <Route path="/" element={<Placeholder title="Today" />} />
                    <Route path="/journal" element={<Placeholder title="Journal" />} />
                    <Route path="/roadmaps" element={<Placeholder title="Roadmaps" />} />
                    <Route path="/settings" element={<Settings />} />
                  </Routes>
                </AppShell>
              </BrowserRouter>
            </QueryClientProvider>
          </ApiProvider>
        </RequireAuth>
      </AuthProvider>
    </ToastProvider>
  )
}

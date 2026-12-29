import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { AppShell } from './layout/AppShell'
import { Placeholder } from './routes/Placeholder'

const queryClient = new QueryClient()

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AppShell>
          <Routes>
            <Route path="/" element={<Placeholder title="Today" />} />
            <Route path="/journal" element={<Placeholder title="Journal" />} />
            <Route path="/roadmaps" element={<Placeholder title="Roadmaps" />} />
            <Route path="/settings" element={<Placeholder title="Settings" />} />
          </Routes>
        </AppShell>
      </BrowserRouter>
    </QueryClientProvider>
  )
}

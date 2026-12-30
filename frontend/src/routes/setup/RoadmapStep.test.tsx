import { screen } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
import { ApiContext } from '../../api/ApiProvider'
import { fakeBackend } from '../../test/fakeApi'
import { ToastProvider } from '../../ui/Toaster'
import { RoadmapStep } from './RoadmapStep'

const draft = { id: 'd1', state: 'draft', goal: 'Old draft goal', raw_input: 'r', kind: 'other', why: null,
  identity_statement: null, title: null, skills: null, background: null, interests: null, budget_amount: null,
  budget_currency: null, target_date: null }

function at(path: string, roadmaps: unknown[]) {
  const b = fakeBackend({ 'GET /roadmaps': () => roadmaps, 'GET /roadmaps/{id}': () => draft })
  render(
    <ToastProvider>
      <ApiContext.Provider value={b.api}>
        <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
          <MemoryRouter initialEntries={[path]}>
            <Routes>
              <Route path="/setup/roadmap" element={<RoadmapStep />} />
              <Route path="/setup/roadmap/:id" element={<RoadmapStep />} />
            </Routes>
          </MemoryRouter>
        </QueryClientProvider>
      </ApiContext.Provider>
    </ToastProvider>,
  )
  return b
}

describe('the roadmap step resumes a draft instead of duplicating it', () => {
  it('opens the existing draft', async () => {
    at('/setup/roadmap', [{ ...draft, state: 'active', id: 'a1' }, draft])
    expect(await screen.findByDisplayValue('Old draft goal')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /save changes/i })).toBeInTheDocument()
  })

  it('starts empty when there is no draft, or when asked for a new one', async () => {
    at('/setup/roadmap', [])
    expect(await screen.findByRole('button', { name: /save and continue/i })).toBeInTheDocument()
  })

  it('starts a new one with ?new even if a draft exists', async () => {
    const b = at('/setup/roadmap?new', [draft])
    expect(await screen.findByRole('button', { name: /save and continue/i })).toBeInTheDocument()
    expect(b.calledWith('GET', '/roadmaps')).toHaveLength(0)
  })
})

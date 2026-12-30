import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { fakeBackend, problem, renderWithApi } from '../../test/fakeApi'
import { Breakdown } from './Breakdown'

const ROADMAP = { id: 'r1', goal: 'Ship an AI feature', title: null, state: 'draft', kind: 'technical' }
const mission = (id: string, title: string, est_minutes = 45, extra = {}) => ({
  id, position: 0, title, full_version: `${title} in full`, ten_min_version: `${title} for 10 min`,
  finish_criteria: `${title} done`, est_minutes, duration_basis: 'estimated', optional: false, state: 'planned', ...extra,
})
const FILLED = {
  structure_version: 1,
  stations: [
    { id: 's1', position: 0, title: 'RAG', project_title: 'Ask your notes', project_description: '',
      missions: [mission('m1', 'Embeddings'), mission('m2', 'Chunking', 55), mission('m3', 'Pipeline', 60)] },
  ],
}
const EMPTY = { structure_version: 0, stations: [] }

function backend(overrides: Record<string, (b: unknown) => unknown> = {}) {
  let structure: unknown = EMPTY
  let polls = 0
  const b = fakeBackend({
    'GET /roadmaps/{id}': () => ROADMAP,
    'GET /roadmaps/{id}/structure': () => structure,
    'POST /roadmaps/{id}/breakdown': () => ({ id: 'j1', kind: 'breakdown', status: 'queued', est_cost_usd: 0.12, progress: {}, result: null, error: null }),
    'GET /jobs/{id}': () => {
      polls += 1
      if (polls < 2) return { id: 'j1', kind: 'breakdown', status: 'running', est_cost_usd: 0.12, progress: { done: 0, total: 3, current: 'reading' }, result: null, error: null }
      structure = FILLED
      return { id: 'j1', kind: 'breakdown', status: 'succeeded', est_cost_usd: 0.12, progress: { done: 2, total: 3, current: 'saving' },
        result: { stations: 1, missions: 3, warnings: ['Two courses overlap on embeddings.'], unsized_items: ['Capstone'] }, error: null }
    },
    'PUT /roadmaps/{id}/structure': (body) => ({ ...(body as object), structure_version: 2 }),
    ...overrides,
  })
  return { ...b, setStructure: (s: unknown) => { structure = s } }
}

const show = (b: ReturnType<typeof backend>) => renderWithApi(<Breakdown roadmapId="r1" pollMs={5} />, b.api)

describe('wizard step 3: a quick breakdown into missions (T053, RA-0, IN-9, PQ-8)', () => {
  it('runs the AI breakdown with progress, then shows estimated missions and the notes (US3-1)', async () => {
    const b = backend()
    show(b)
    await userEvent.click(await screen.findByRole('button', { name: /break it down with ai/i }))
    expect(await screen.findByText(/reading your roadmap/i)).toBeInTheDocument()
    expect(await screen.findByDisplayValue('Embeddings')).toBeInTheDocument()
    expect(screen.getAllByText('estimated')).toHaveLength(3)
    expect(screen.getByText(/two courses overlap/i)).toBeInTheDocument()
    expect(screen.getByText(/capstone/i)).toBeInTheDocument()
  })

  it('switches to entry by hand when the AI is unavailable (US3-3)', async () => {
    const b = backend({ 'POST /roadmaps/{id}/breakdown': () => problem(503, { detail: 'AI isn\u2019t available.', fallback: 'manual' }) })
    show(b)
    await userEvent.click(await screen.findByRole('button', { name: /break it down with ai/i }))
    expect(await screen.findByRole('heading', { name: /station 1/i })).toBeInTheDocument()
    expect(screen.getByText(/add your stations and missions by hand/i)).toBeInTheDocument()
  })

  it('saves stations and missions entered by hand (US3-3)', async () => {
    const b = backend()
    show(b)
    await userEvent.click(await screen.findByRole('button', { name: /enter it by hand/i }))
    const st = screen.getByRole('group', { name: /station 1/i })
    await userEvent.type(within(st).getByLabelText(/station name/i), 'Lines')
    await userEvent.type(within(st).getByLabelText(/project to show/i), '50 boxes')
    await userEvent.type(within(st).getByLabelText(/^mission$/i), 'Ellipses')
    // Typing a title must not fold the new mission away mid-entry (found in the browser run).
    expect(within(st).getByLabelText(/^mission$/i).closest('details')).toHaveAttribute('open')
    await userEvent.clear(within(st).getByLabelText(/minutes/i))
    await userEvent.type(within(st).getByLabelText(/minutes/i), '40')
    await userEvent.type(within(st).getByLabelText(/10-minute version/i), 'Draw 10 ellipses')
    await userEvent.type(within(st).getByLabelText(/full version/i), 'Two pages of ellipses')
    await userEvent.type(within(st).getByLabelText(/done when/i), 'Two pages done')
    await userEvent.click(screen.getByRole('button', { name: /save/i }))
    await waitFor(() => expect(b.calledWith('PUT', '/roadmaps/r1/structure')).toHaveLength(1))
    expect(b.calledWith('PUT', '/roadmaps/r1/structure')[0].body).toEqual({
      structure_version: 0,
      stations: [{ id: null, title: 'Lines', project_title: '50 boxes', project_description: '', missions: [
        { id: null, title: 'Ellipses', est_minutes: 40, ten_min_version: 'Draw 10 ellipses', full_version: 'Two pages of ellipses',
          finish_criteria: 'Two pages done', optional: false },
      ] }],
    })
    expect(await screen.findByRole('status')).toHaveTextContent(/saved/i)
    expect(screen.getByRole('link', { name: /next: your plan rules/i })).toHaveAttribute('href', '/setup/policy/r1')
  })

  it('keeps edits: rename, split, merge, reorder, optional (US3-2)', async () => {
    const b = backend()
    b.setStructure(FILLED)
    show(b)
    const title = await screen.findByDisplayValue('Embeddings')
    await userEvent.clear(title)
    await userEvent.type(title, 'Embeddings 101')
    await userEvent.click(screen.getByRole('button', { name: /split chunking/i }))
    expect(screen.queryByRole('button', { name: /merge pipeline/i })).toBeNull() // last one: nothing after it
    await userEvent.click(screen.getByRole('button', { name: /move chunking \(part 2\) up/i }))
    await userEvent.click(screen.getByRole('checkbox', { name: /pipeline.*optional/i }))
    await userEvent.click(screen.getByRole('button', { name: /save/i }))
    await waitFor(() => expect(b.calledWith('PUT', '/roadmaps/r1/structure')).toHaveLength(1))
    const sent = b.calledWith('PUT', '/roadmaps/r1/structure')[0].body as { structure_version: number; stations: { missions: { id: string | null; title: string; optional: boolean; est_minutes: number }[] }[] }
    expect(sent.structure_version).toBe(1)
    expect(sent.stations[0].missions.map((m) => [m.id, m.title, m.est_minutes])).toEqual([
      ['m1', 'Embeddings 101', 45],
      [null, 'Chunking (part 2)', 27],
      ['m2', 'Chunking (part 1)', 28],
      ['m3', 'Pipeline', 60],
    ])
    expect(sent.stations[0].missions[3].optional).toBe(true)
  })

  it('merges a mission with the next one', async () => {
    const b = backend()
    b.setStructure(FILLED)
    show(b)
    await userEvent.click(await screen.findByRole('button', { name: /merge embeddings/i }))
    expect(screen.getByDisplayValue('Embeddings + Chunking')).toBeInTheDocument()
    expect(screen.queryByDisplayValue('Chunking')).toBeNull()
  })

  it('lists what to fix when the server refuses the structure', async () => {
    const b = backend({
      'PUT /roadmaps/{id}/structure': () => problem(422, { detail: 'The structure needs a few fixes',
        errors: ['station 1, mission 1: 10-minute version is required'] }),
    })
    b.setStructure(FILLED)
    show(b)
    await userEvent.click(await screen.findByRole('button', { name: /save/i }))
    expect(await screen.findByText(/10-minute version is required/i)).toBeInTheDocument()
  })

  it('asks before an AI step that costs more than $1 (design §4.5)', async () => {
    const b = backend({
      'POST /roadmaps/{id}/breakdown': () => ({ id: 'j9', kind: 'breakdown', status: 'awaiting_confirm', est_cost_usd: 1.4, progress: {}, result: null, error: null }),
      'GET /jobs/{id}': () => ({ id: 'j9', kind: 'breakdown', status: 'awaiting_confirm', est_cost_usd: 1.4, progress: {}, result: null, error: null }),
      'POST /jobs/{id}/confirm': () => ({ status: 'queued' }),
    })
    show(b)
    await userEvent.click(await screen.findByRole('button', { name: /break it down with ai/i }))
    expect(await screen.findByText(/\$1\.40/)).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: /go ahead/i }))
    await waitFor(() => expect(b.calledWith('POST', '/jobs/j9/confirm')).toHaveLength(1))
  })
})

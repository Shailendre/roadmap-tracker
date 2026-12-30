import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { fakeBackend, problem, renderWithApi } from '../../test/fakeApi'
import { Instructor } from './Instructor'

const NAMES = {
  suggestions: [
    { name: 'Professor Agenty', reason: 'A friendly guide for building AI agents.' },
    { name: 'Dr. Vector', reason: 'Named after the embeddings behind RAG.' },
    { name: 'Coach Tensor', reason: 'Keeps you training.' },
  ],
}
function backend({ names = () => NAMES as unknown, current = { name: null as string | null, tone: 'balanced' } } = {}) {
  return fakeBackend({
    'GET /roadmaps/{id}': () => ({ id: 'r1', goal: 'Ship an AI agent feature', state: 'draft' }),
    'GET /roadmaps/{id}/instructor': () => current,
    'POST /roadmaps/{id}/instructor/suggestions': names,
    'PUT /roadmaps/{id}/instructor': (b) => ({ tone: 'balanced', ...(b as object) }),
  })
}
const show = (b: ReturnType<typeof backend>) => renderWithApi(<Instructor roadmapId="r1" />, b.api)

describe('wizard step 6: meet my instructor (T073, US6, IN-1, IN-5)', () => {
  it('suggests three names with reasons; picking one saves it with the balanced tone (US6-1, US6-2)', async () => {
    const b = backend()
    show(b)
    const cards = await screen.findAllByRole('radio', { name: /professor agenty|dr\. vector|coach tensor/i })
    expect(cards).toHaveLength(3)
    expect(screen.getByText(/a friendly guide for building ai agents/i)).toBeInTheDocument()
    expect(screen.getByRole('radio', { name: /^balanced/i })).toBeChecked()
    const save = screen.getByRole('button', { name: /save my instructor/i })
    expect(save).toBeDisabled()
    await userEvent.click(screen.getByRole('radio', { name: /dr\. vector/i }))
    await userEvent.click(save)
    await waitFor(() => expect(b.calledWith('PUT', '/roadmaps/r1/instructor')).toHaveLength(1))
    expect(b.calledWith('PUT', '/roadmaps/r1/instructor')[0].body).toEqual({ name: 'Dr. Vector', tone: 'balanced' })
  })

  it('takes a typed name and a chosen tone', async () => {
    const b = backend()
    show(b)
    await userEvent.type(await screen.findByLabelText(/or type your own/i), 'Ms. Patience')
    await userEvent.click(screen.getByRole('radio', { name: /^strict/i }))
    await userEvent.click(screen.getByRole('button', { name: /save my instructor/i }))
    await waitFor(() => expect(b.calledWith('PUT', '/roadmaps/r1/instructor')).toHaveLength(1))
    expect(b.calledWith('PUT', '/roadmaps/r1/instructor')[0].body).toEqual({ name: 'Ms. Patience', tone: 'strict' })
    expect(await screen.findByRole('link', { name: /next: review your plan/i })).toHaveAttribute('href', '/setup/review/r1')
  })

  it('without AI, asks for a typed name and says so plainly (constitution V)', async () => {
    show(backend({ names: () => problem(503, { fallback: 'type_name' }) }))
    expect(await screen.findByText(/no name ideas right now/i)).toBeInTheDocument()
    expect(screen.queryAllByRole('radio', { name: /professor/i })).toHaveLength(0)
    expect(screen.getByLabelText(/type a name/i)).toBeInTheDocument()
  })

  it('opens with the saved name and tone', async () => {
    show(backend({ current: { name: 'Coach Tensor', tone: 'gentle' } }))
    expect(await screen.findByRole('radio', { name: /coach tensor/i })).toBeChecked()
    expect(screen.getByRole('radio', { name: /^gentle/i })).toBeChecked()
    expect(screen.getByRole('button', { name: /save my instructor/i })).toBeEnabled()
  })
})

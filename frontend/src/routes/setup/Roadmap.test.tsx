import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { fakeBackend, renderWithApi } from '../../test/fakeApi'
import { Roadmap } from './Roadmap'

const PASTE = 'AI Engineering\n1. Python for AI https://example.org/python\n2. RAG — https://example.org/rag?x=1&y=2\n'
const defaults = (quiz_floor: boolean) => ({
  working_target_min: 30, free_target_min: 60, skip_allowance: 2, skip_period: 'month',
  streak_rule: 'a_allowance_holds', quiz_floor, learning_factor: 1.5, assume_skips_used: true,
})
const SAVED = {
  id: 'r1', state: 'draft', title: null, goal: 'Ship an AI feature', raw_input: PASTE, kind: 'technical',
  skills: 'Python', background: null, interests: null, budget_amount: null, budget_currency: null,
  target_date: null, why: 'So I can lead the AI work', identity_statement: 'an AI engineer who ships',
  ai_cap_usd: 10, ai_spent_usd: 0, policy_defaults: defaults(true), created_at: '2027-01-06T04:00:00Z',
}

function backend() {
  return fakeBackend({
    'POST /roadmaps': (b) => ({ ...SAVED, ...(b as object), id: 'new' }),
    'GET /roadmaps/{id}': () => SAVED,
    'PATCH /roadmaps/{id}': (b) => ({ ...SAVED, ...(b as object) }),
  })
}

describe('wizard step 2: my roadmap, goal and why (T042, RM-1, RM-2, GN-1, MO-1)', () => {
  it('needs the goal, the roadmap and the kind before it can save (US2-1)', async () => {
    renderWithApi(<Roadmap onSaved={() => {}} />, backend().api)
    const save = screen.getByRole('button', { name: /save/i })
    expect(save).toBeDisabled()
    await userEvent.type(screen.getByLabelText(/your goal/i), 'Ship an AI feature')
    await userEvent.click(screen.getByLabelText(/your roadmap/i))
    await userEvent.paste(PASTE)
    expect(save).toBeDisabled()
    await userEvent.click(screen.getByRole('radio', { name: /technical/i }))
    expect(save).toBeEnabled()
    await userEvent.clear(screen.getByLabelText(/your goal/i))
    await userEvent.type(screen.getByLabelText(/your goal/i), '   ')
    expect(save).toBeDisabled()
  })

  it('sends the pasted text, the why and the identity exactly as given (US2-2, US2-4)', async () => {
    const b = backend()
    const onSaved = vi.fn()
    renderWithApi(<Roadmap onSaved={onSaved} />, b.api)
    await userEvent.type(screen.getByLabelText(/your goal/i), 'Ship an AI feature')
    await userEvent.click(screen.getByLabelText(/your roadmap/i))
    await userEvent.paste(PASTE)
    await userEvent.click(screen.getByRole('radio', { name: /other/i }))
    await userEvent.click(screen.getByLabelText(/why does this matter/i))
    await userEvent.paste('  For my family.\nAnd me. ')
    await userEvent.type(screen.getByLabelText(/i.m becoming/i), 'someone who finishes')
    await userEvent.click(screen.getByRole('button', { name: /save/i }))
    await waitFor(() => expect(onSaved).toHaveBeenCalledWith('new'))
    const [call] = b.calledWith('POST', '/roadmaps')
    expect(call.body).toMatchObject({
      goal: 'Ship an AI feature', raw_input: PASTE, kind: 'other',
      why: '  For my family.\nAnd me. ', identity_statement: 'someone who finishes',
      skills: null, budget_amount: null, budget_currency: null, target_date: null,
    })
  })

  it('leaves why and identity out when skipped: nothing is invented (US2-4)', async () => {
    const b = backend()
    renderWithApi(<Roadmap onSaved={() => {}} />, b.api)
    expect(screen.getByLabelText(/why does this matter/i)).not.toBeRequired()
    await userEvent.type(screen.getByLabelText(/your goal/i), 'Learn to draw')
    await userEvent.type(screen.getByLabelText(/your roadmap/i), 'Drawabox lessons 1-7')
    await userEvent.click(screen.getByRole('radio', { name: /other/i }))
    await userEvent.click(screen.getByRole('button', { name: /save/i }))
    await waitFor(() => expect(b.calledWith('POST', '/roadmaps')).toHaveLength(1))
    expect(b.calledWith('POST', '/roadmaps')[0].body).toMatchObject({ why: null, identity_statement: null })
  })

  it('says what the kind sets, and that it can change later (US2-3)', async () => {
    renderWithApi(<Roadmap onSaved={() => {}} />, backend().api)
    await userEvent.click(screen.getByRole('radio', { name: /technical/i }))
    expect(screen.getByText(/quiz/i)).toHaveTextContent(/on/i)
    await userEvent.click(screen.getByRole('radio', { name: /other/i }))
    expect(screen.getByText(/quiz/i)).toHaveTextContent(/off/i)
  })

  it('limits the roadmap to 50,000 characters and shows the count (US2-2)', async () => {
    renderWithApi(<Roadmap onSaved={() => {}} />, backend().api)
    const box = screen.getByLabelText(/your roadmap/i)
    expect(box).toHaveAttribute('maxlength', '50000')
    await userEvent.type(box, 'abc')
    expect(screen.getByText('3 / 50,000')).toBeInTheDocument()
  })

  it('sends a budget only with its currency', async () => {
    const b = backend()
    renderWithApi(<Roadmap onSaved={() => {}} />, b.api)
    await userEvent.type(screen.getByLabelText(/your goal/i), 'g')
    await userEvent.type(screen.getByLabelText(/your roadmap/i), 'r')
    await userEvent.click(screen.getByRole('radio', { name: /technical/i }))
    await userEvent.click(screen.getByText(/more about you/i))
    await userEvent.type(screen.getByLabelText(/budget/i), '120')
    await userEvent.click(screen.getByRole('button', { name: /save/i }))
    await waitFor(() => expect(b.calledWith('POST', '/roadmaps')).toHaveLength(1))
    expect(b.calledWith('POST', '/roadmaps')[0].body).toMatchObject({ budget_amount: 120, budget_currency: 'USD' })
  })
})

describe('editing my roadmap later (US2-4: editable later)', () => {
  it('prefills what was saved and sends a cleared why as null', async () => {
    const b = backend()
    const onSaved = vi.fn()
    renderWithApi(<Roadmap roadmapId="r1" onSaved={onSaved} />, b.api)
    expect(await screen.findByLabelText(/your goal/i)).toHaveValue('Ship an AI feature')
    expect(screen.getByLabelText(/your roadmap/i)).toHaveValue(PASTE)
    expect(screen.getByRole('radio', { name: /technical/i })).toBeChecked()
    expect(screen.getByLabelText(/i.m becoming/i)).toHaveValue('an AI engineer who ships')
    await userEvent.clear(screen.getByLabelText(/why does this matter/i))
    await userEvent.click(screen.getByRole('button', { name: /save/i }))
    await waitFor(() => expect(onSaved).toHaveBeenCalledWith('r1'))
    expect(b.calledWith('POST', '/roadmaps')).toHaveLength(0)
    const [call] = b.calledWith('PATCH', '/roadmaps/r1')
    expect(call.body).toMatchObject({ why: null, identity_statement: 'an AI engineer who ships', skills: 'Python' })
  })
})

import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { fakeBackend, problem, renderWithApi } from '../../test/fakeApi'
import { Policy } from './Policy'

const DEFAULTS = {
  version: 0, effective_from: null, working_target_min: 30, free_target_min: 60, skip_allowance: 2,
  skip_period: 'month', streak_rule: 'a_allowance_holds',
  streak_rule_sentence: 'You have 2 skips a month. If you miss a day without using a skip, your streak restarts. Your best streak is always kept.',
  quiz_floor: true, learning_factor: 1.5, assume_skips_used: true,
}
const SLOTS = [
  { id: 's1', day_type: 'working', weekdays: [0, 1, 3, 4], week_index: null, start_local: '20:00', length_min: 30,
    cue: 'dinner', place: 'my desk', state: 'confirmed', intention: 'After dinner, at 8:00 pm, I will study at my desk', short: false },
  { id: 's2', day_type: 'working', weekdays: [2], week_index: null, start_local: '21:30', length_min: 30,
    cue: null, place: null, state: 'confirmed', intention: 'At 9:30 pm, I will study', short: false },
]

function backend(policy: object = DEFAULTS, slots: object[] = SLOTS) {
  return fakeBackend({
    'GET /roadmaps/{id}/policy': () => policy,
    'GET /slots': () => slots,
    'PUT /roadmaps/{id}/policy': (b) => ({ ...DEFAULTS, ...(b as object), version: 1 }),
  })
}
const SECTIONS = [/daily targets/i, /study slots/i, /skips/i, /streak/i, /quiz/i, /learning time/i]
const show = (b: ReturnType<typeof backend>) => renderWithApi(<Policy roadmapId="r1" />, b.api)
const confirmAll = async () => {
  for (const name of SECTIONS) {
    const section = screen.getByRole('group', { name })
    const box = within(section).getByRole('checkbox', { name: /looks right/i })
    if (!(box as HTMLInputElement).checked) await userEvent.click(box)
  }
}

describe('wizard step 4: my learning plan policy (T059, US4, PP-2 to PP-7)', () => {
  it('opens with the defaults, and saves only once each setting is confirmed (US4-1)', async () => {
    const b = backend()
    show(b)
    expect(await screen.findByLabelText(/working day/i)).toHaveValue(30)
    expect(screen.getByLabelText(/free day/i)).toHaveValue(60)
    expect(screen.getByRole('radio', { name: /skips within the allowance keep/i })).toBeChecked()
    const save = screen.getByRole('button', { name: /save my plan rules/i })
    expect(save).toBeDisabled()
    await confirmAll()
    expect(save).toBeEnabled()
    await userEvent.click(save)
    await waitFor(() => expect(b.calledWith('PUT', '/roadmaps/r1/policy')).toHaveLength(1))
    expect(b.calledWith('PUT', '/roadmaps/r1/policy')[0].body).toEqual({
      working_target_min: 30, free_target_min: 60, skip_allowance: 2, skip_period: 'month',
      streak_rule: 'a_allowance_holds', quiz_floor: true, learning_factor: 1.5, assume_skips_used: true,
    })
    expect(await screen.findByRole('status')).toHaveTextContent(/saved/i)
  })

  it('shows every confirmed slot, read-only, with a way to change them (D23)', async () => {
    show(backend())
    const slots = await screen.findByRole('group', { name: /study slots/i })
    expect(within(slots).getByText('After dinner, at 8:00 pm, I will study at my desk')).toBeInTheDocument()
    expect(within(slots).getByText(/Wed/)).toBeInTheDocument()
    expect(within(slots).getByRole('link', { name: /change slots/i })).toHaveAttribute('href', '/setup/slots')
    expect(within(slots).queryByRole('textbox')).toBeNull()
  })

  it('warns when there is no confirmed slot yet', async () => {
    show(backend(DEFAULTS, []))
    expect(await screen.findByText(/no study slots yet/i)).toBeInTheDocument()
  })

  it('says the chosen streak rule back in a plain sentence, live (US4-2)', async () => {
    show(backend())
    await userEvent.click(await screen.findByRole('radio', { name: /planning budget only/i }))
    expect(screen.getByText('Every missed day restarts your streak. Your best streak is always kept.')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('radio', { name: /^no skips/i }))
    expect(screen.getByText(/there are no skips/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/how many skips/i)).toBeDisabled()
    expect(screen.getByLabelText(/how many skips/i)).toHaveValue(0)
  })

  it('counts a change as reviewed, and edits the skip count and period (PP-5)', async () => {
    const b = backend()
    show(b)
    const skips = await screen.findByLabelText(/how many skips/i)
    await userEvent.clear(skips)
    await userEvent.type(skips, '1')
    await userEvent.selectOptions(screen.getByLabelText(/^per$/i), 'week')
    expect(within(screen.getByRole('group', { name: /skips/i })).getByRole('checkbox', { name: /looks right/i })).toBeChecked()
    expect(screen.getByText(/you have 1 skip a week/i)).toBeInTheDocument()
  })

  it('opens a saved policy as already confirmed', async () => {
    show(backend({ ...DEFAULTS, version: 2, working_target_min: 45, quiz_floor: false }))
    expect(await screen.findByLabelText(/working day/i)).toHaveValue(45)
    expect(screen.getByRole('button', { name: /save my plan rules/i })).toBeEnabled()
    expect(screen.getByRole('checkbox', { name: /offer a 5-minute quiz/i })).not.toBeChecked()
  })

  it('lists what to fix when the server refuses', async () => {
    const b = fakeBackend({
      'GET /roadmaps/{id}/policy': () => ({ ...DEFAULTS, version: 1 }),
      'GET /slots': () => SLOTS,
      'PUT /roadmaps/{id}/policy': () => problem(422, { errors: ['working-day target must be between 10 and 240 minutes'] }),
    })
    show(b)
    await userEvent.click(await screen.findByRole('button', { name: /save my plan rules/i }))
    expect(await screen.findByText(/working-day target must be between/i)).toBeInTheDocument()
  })

  it('leads on to the finish date once the rules are saved', async () => {
    show(backend({ ...DEFAULTS, version: 1 }))
    expect(await screen.findByRole('link', { name: /next: your finish date/i })).toHaveAttribute('href', '/setup/estimate/r1')
  })
})

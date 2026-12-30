import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { fakeBackend, renderWithApi } from '../../test/fakeApi'
import { Week } from './Week'

const EMPTY_WEEK = { version: 0, effective_from: null, pattern_weeks: 1, pattern_anchor: '2027-01-04', work_blocks: [], commitments: [] }
const NEW_ME = { tz: 'UTC', learner_type: null, wake_local: '07:00', quiet_start_local: '22:30', after_work_gap_min: 30 }

function backend() {
  return fakeBackend({
    'GET /me': () => NEW_ME,
    'PUT /me': (b) => ({ ...NEW_ME, ...(b as object) }),
    'GET /availability': () => EMPTY_WEEK,
    'PUT /availability': (b) => ({ ...(b as object), version: 1, effective_from: '2027-01-06' }),
  })
}

const day = (name: string, scope: HTMLElement = document.body) =>
  within(scope).getByRole('checkbox', { name })

describe('wizard step 1: my week (T037, SC-1, SC-2, SC-4, PQ-1)', () => {
  it('asks a professional about office days, and a student only about commitments', async () => {
    renderWithApi(<Week onDone={() => {}} />, backend().api)
    await userEvent.click(await screen.findByRole('radio', { name: /student/i }))
    expect(screen.queryByRole('group', { name: /office days/i })).toBeNull()
    expect(screen.getByRole('heading', { name: /fixed commitments/i })).toBeVisible()
    await userEvent.click(screen.getByRole('radio', { name: /professional/i }))
    expect(screen.getByRole('group', { name: /office days/i })).toBeVisible()
  })

  it('saves office hours, commute and an unlabelled commitment as a new week', async () => {
    const b = backend()
    const onDone = vi.fn()
    renderWithApi(<Week onDone={onDone} />, b.api)
    await userEvent.click(await screen.findByRole('radio', { name: /professional/i }))
    const office = screen.getByRole('group', { name: /office days/i })
    for (const d of ['Mon', 'Tue', 'Wed', 'Thu', 'Fri']) await userEvent.click(day(d, office))
    await userEvent.clear(screen.getByLabelText(/office starts/i))
    await userEvent.type(screen.getByLabelText(/office starts/i), '09:30')
    await userEvent.clear(screen.getByLabelText(/office ends/i))
    await userEvent.type(screen.getByLabelText(/office ends/i), '18:30')
    await userEvent.clear(screen.getByLabelText(/commute/i))
    await userEvent.type(screen.getByLabelText(/commute/i), '60')
    await userEvent.click(screen.getByRole('button', { name: /add a commitment/i }))
    // no label typed: never required (PQ-1)
    await userEvent.click(screen.getByRole('button', { name: /save my week/i }))

    await waitFor(() => expect(onDone).toHaveBeenCalled())
    const me = b.calledWith('PUT', '/me')[0].body as Record<string, unknown>
    expect(me.learner_type).toBe('professional')
    expect(typeof me.tz).toBe('string')
    const week = b.calledWith('PUT', '/availability')[0].body as {
      work_blocks: Record<string, unknown>[]
      commitments: Record<string, unknown>[]
    }
    expect(week.work_blocks).toHaveLength(5)
    expect(week.work_blocks[0]).toMatchObject({
      week_index: 0, weekday: 0, start_local: '09:30', end_local: '18:30',
      commute_before_min: 60, commute_after_min: 60, late_until_local: null,
    })
    expect(week.commitments).toHaveLength(1)
    expect(week.commitments[0].label).toBeNull()
  })

  it('records a regular late day', async () => {
    const b = backend()
    renderWithApi(<Week onDone={() => {}} />, b.api)
    await userEvent.click(await screen.findByRole('radio', { name: /professional/i }))
    await userEvent.click(day('Wed', screen.getByRole('group', { name: /office days/i })))
    await userEvent.click(day('Wed', screen.getByRole('group', { name: /late days/i })))
    await userEvent.clear(screen.getByLabelText(/late until/i))
    await userEvent.type(screen.getByLabelText(/late until/i), '20:00')
    await userEvent.click(screen.getByRole('button', { name: /save my week/i }))
    await waitFor(() => expect(b.calledWith('PUT', '/availability')).toHaveLength(1))
    const week = b.calledWith('PUT', '/availability')[0].body as { work_blocks: Record<string, unknown>[] }
    expect(week.work_blocks[0]).toMatchObject({ weekday: 2, late_until_local: '20:00' })
  })

  it('supports a rotating shift pattern of up to 4 weeks', async () => {
    const b = backend()
    renderWithApi(<Week onDone={() => {}} />, b.api)
    await userEvent.click(await screen.findByRole('radio', { name: /professional/i }))
    await userEvent.selectOptions(screen.getByLabelText(/repeats every/i), '2')
    const week2 = screen.getByRole('group', { name: /office days, week 2/i })
    await userEvent.click(day('Sat', week2))
    await userEvent.click(screen.getByRole('button', { name: /save my week/i }))
    await waitFor(() => expect(b.calledWith('PUT', '/availability')).toHaveLength(1))
    const sent = b.calledWith('PUT', '/availability')[0].body as {
      pattern_weeks: number
      work_blocks: Record<string, unknown>[]
    }
    expect(sent.pattern_weeks).toBe(2)
    expect(sent.work_blocks).toEqual([expect.objectContaining({ week_index: 1, weekday: 5 })])
    expect(screen.getByLabelText(/repeats every/i).querySelectorAll('option')).toHaveLength(4)
  })
})

describe('editing an existing week (D22: the week is tentative)', () => {
  it('prefills the saved week and profile', async () => {
    const b = fakeBackend({
      'GET /me': () => ({ ...NEW_ME, tz: 'Asia/Kolkata', learner_type: 'professional' }),
      'GET /availability': () => ({
        ...EMPTY_WEEK,
        version: 3,
        work_blocks: [0, 1].map((weekday) => ({
          week_index: 0, weekday, start_local: '10:00', end_local: '19:00',
          commute_before_min: 45, commute_after_min: 45, late_until_local: weekday === 1 ? '21:00' : null,
        })),
        commitments: [{ week_index: null, weekday: 2, start_local: '18:00', end_local: '19:00', label: 'gym' }],
      }),
    })
    renderWithApi(<Week onDone={() => {}} />, b.api)
    expect(await screen.findByRole('radio', { name: /professional/i })).toBeChecked()
    const office = await screen.findByRole('group', { name: /office days/i })
    await waitFor(() => expect(day('Mon', office)).toBeChecked())
    expect(day('Wed', office)).not.toBeChecked()
    expect(screen.getByLabelText(/office starts/i)).toHaveValue('10:00')
    expect(screen.getByLabelText(/commute/i)).toHaveValue(45)
    expect(day('Tue', screen.getByRole('group', { name: /late days/i }))).toBeChecked()
    expect(screen.getByLabelText(/late until/i)).toHaveValue('21:00')
    expect(screen.getByLabelText(/name \(optional\)/i)).toHaveValue('gym')
    expect(screen.getByLabelText(/time zone/i)).toHaveValue('Asia/Kolkata')
  })
})

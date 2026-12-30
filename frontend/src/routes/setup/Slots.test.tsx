import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { fakeBackend, renderWithApi } from '../../test/fakeApi'
import { Slots } from './Slots'

const SUGGESTED = [
  { id: null, day_type: 'working', weekdays: [0, 1, 2, 3, 4], week_index: null, start_local: '20:00', length_min: 30, cue: null, place: null, state: 'suggested', intention: 'At 8:00 pm, I will study', short: false },
  { id: null, day_type: 'free', weekdays: [5, 6], week_index: null, start_local: '09:00', length_min: 20, cue: null, place: null, state: 'suggested', intention: 'At 9:00 am, I will study', short: true },
]

function backend(kept: Record<string, unknown>[] = []) {
  return fakeBackend({
    'POST /availability/suggest-slots': () => SUGGESTED,
    'GET /slots': () => kept,
    'POST /slots': (b) => {
      const slot = { ...(b as object), id: 'slot-1', week_index: null, short: false, intention: 'After dinner, at 8:30 pm, I will study at my desk' }
      kept.push(slot)
      return slot
    },
    'PATCH /slots/{id}': (b) => ({ ...kept[0], ...(b as object) }),
  })
}

describe('wizard step 2: slots as plans (T038, SC-5, MO-2)', () => {
  it('shows suggestions in plain words and flags a short one', async () => {
    renderWithApi(<Slots />, backend().api)
    expect(await screen.findByText('Working days · Mon–Fri')).toBeVisible()
    expect(screen.getByText('Free days · Sat, Sun')).toBeVisible()
    expect(screen.getByText(/only 20 min fit/i)).toBeVisible()
    expect(screen.getByText(/only slots you keep are used/i)).toBeVisible()
  })

  it('keeps a moved slot with cue and place, previewing the intention', async () => {
    const b = backend()
    renderWithApi(<Slots />, b.api)
    const time = (await screen.findAllByLabelText(/^time/i))[0]
    await userEvent.clear(time)
    await userEvent.type(time, '20:30')
    await userEvent.type(screen.getAllByLabelText(/^after/i)[0], 'dinner')
    await userEvent.type(screen.getAllByLabelText(/^where/i)[0], 'my desk')
    expect(screen.getByText('After dinner, at 8:30 pm, I will study at my desk')).toBeVisible()
    await userEvent.click(screen.getAllByRole('button', { name: /keep this slot/i })[0])
    await waitFor(() => expect(b.calledWith('POST', '/slots')).toHaveLength(1))
    expect(b.calledWith('POST', '/slots')[0].body).toEqual({
      day_type: 'working', weekdays: [0, 1, 2, 3, 4], week_index: null,
      start_local: '20:30', length_min: 30, cue: 'dinner', place: 'my desk', state: 'confirmed',
    })
  })

  it('removes a kept slot by retiring it', async () => {
    const kept = [{ ...SUGGESTED[0], id: 'slot-1', state: 'confirmed', intention: 'At 8:00 pm, I will study' }]
    const b = backend(kept)
    renderWithApi(<Slots />, b.api)
    await userEvent.click(await screen.findByRole('button', { name: /remove/i }))
    await waitFor(() => expect(b.calledWith('PATCH', '/slots/slot-1')).toHaveLength(1))
    expect(b.calledWith('PATCH', '/slots/slot-1')[0].body).toEqual({ state: 'retired' })
  })

  it('"not this one" drops a suggestion without saving anything', async () => {
    const b = backend()
    renderWithApi(<Slots />, b.api)
    await userEvent.click((await screen.findAllByRole('button', { name: /not this one/i }))[1])
    expect(screen.queryByText('Free days · Sat, Sun')).toBeNull()
    expect(b.calledWith('POST', '/slots')).toHaveLength(0)
  })
})

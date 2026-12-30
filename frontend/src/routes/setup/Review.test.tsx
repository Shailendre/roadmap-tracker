import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { fakeBackend, problem, renderWithApi } from '../../test/fakeApi'
import { Review } from './Review'

const ESTIMATE = {
  total_minutes: 180, session_count: 6, weekly_load_min: 210, start_date: '2027-01-04', finish_date: '2027-01-09',
  basis: 'estimated', target_date: null, achievable: null, fixes: [], first_days: [],
}
const PLAN = {
  id: 'p1', version: 1, start_date: '2027-01-04', finish_date: '2027-01-09', total_minutes: 180, session_count: 6,
  first_session: { date: '2027-01-04', start_local: '20:00', intention: 'After dinner, at 8:00 pm, I will study at my desk' },
}
function backend(accept: () => unknown = () => PLAN, instructor = { name: 'Professor Agenty', tone: 'balanced' }) {
  return fakeBackend({
    'GET /roadmaps/{id}': () => ({ id: 'r1', goal: 'Ship an AI agent feature', state: 'draft', why: 'Lead the AI work' }),
    'GET /roadmaps/{id}/instructor': () => instructor,
    'GET /roadmaps/{id}/policy': () => ({ version: 1, streak_rule_sentence: 'Every missed day restarts your streak. Your best streak is always kept.' }),
    'POST /roadmaps/{id}/estimate': () => ESTIMATE,
    'POST /roadmaps/{id}/accept': accept,
  })
}
const show = (b: ReturnType<typeof backend>) => renderWithApi(<Review roadmapId="r1" />, b.api)

describe('Review + Accept (T073, US5-4, US6)', () => {
  it('sums up the plan before accepting', async () => {
    show(backend())
    expect(await screen.findAllByText('Ship an AI agent feature')).toHaveLength(2) // header + summary
    expect(screen.getByText(/lead the ai work/i)).toBeInTheDocument()
    expect(await screen.findByText(/sat 9 jan 2027/i)).toBeInTheDocument()
    expect(screen.getByText(/professor agenty, balanced/i)).toBeInTheDocument()
    expect(screen.getByText(/every missed day restarts your streak/i)).toBeInTheDocument()
  })

  it('accepts the plan and names the first session with the instructor (US5-4)', async () => {
    const b = backend()
    show(b)
    await userEvent.click(await screen.findByRole('button', { name: /accept this plan/i }))
    expect(await screen.findByRole('status')).toHaveTextContent(
      /plan accepted\. first session: mon 4 jan with professor agenty\. after dinner, at 8:00 pm, i will study at my desk/i)
    expect(b.calledWith('POST', '/roadmaps/r1/accept')).toHaveLength(1)
  })

  it('lists what is missing when the plan cannot be accepted yet', async () => {
    show(backend(() => problem(409, { reasons: ['Review and save your plan rules (step 4).'] })))
    await userEvent.click(await screen.findByRole('button', { name: /accept this plan/i }))
    expect(await screen.findByRole('alert')).toHaveTextContent(/review and save your plan rules/i)
  })

  it('points to the instructor step when no instructor is chosen yet', async () => {
    show(backend(undefined, { name: null as unknown as string, tone: 'balanced' }))
    expect(await screen.findByRole('link', { name: /choose your instructor/i })).toHaveAttribute('href', '/setup/instructor/r1')
  })
})

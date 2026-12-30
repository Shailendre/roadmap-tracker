import { act, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { fakeBackend, problem, renderWithApi } from '../../test/fakeApi'
import { Estimate } from './Estimate'

const POLICY = {
  version: 1, effective_from: null, working_target_min: 30, free_target_min: 60, skip_allowance: 2,
  skip_period: 'month', streak_rule: 'a_allowance_holds', streak_rule_sentence: '…',
  quiz_floor: true, learning_factor: 1.5, assume_skips_used: false,
}
const days = (first: object[]) => [
  ...first,
  ...Array.from({ length: 14 - first.length }, (_, i) => ({
    date: `2027-01-${String(4 + first.length + i).padStart(2, '0')}`, day_type: 'free', missions: [], minutes: 0,
  })),
]
const ESTIMATE = {
  total_minutes: 180, session_count: 6, weekly_load_min: 210, start_date: '2027-01-04', finish_date: '2027-01-09',
  basis: 'estimated', target_date: null, achievable: null, fixes: [],
  first_days: days([
    { date: '2027-01-04', day_type: 'working', missions: ['Python'], minutes: 30 },
    { date: '2027-01-05', day_type: 'working', missions: ['Python'], minutes: 30 },
  ]),
}
const LATE = {
  ...ESTIMATE, target_date: '2027-01-07', achievable: false,
  fixes: [
    { kind: 'raise_working_target', label: '+15 min on working days', finish_date: '2027-01-07',
      patch: { policy: { working_target_min: 45 } } },
    { kind: 'mark_optional', label: 'Mark “Embeddings” optional', finish_date: '2027-01-08',
      patch: { optional_mission_ids: ['m2'] } },
    { kind: 'move_target_date', label: 'Move the target date to 9 Jan', finish_date: '2027-01-09',
      patch: { target_date: '2027-01-09' } },
  ],
}
const mission = (id: string, title: string) => ({
  id, title, full_version: 'f', ten_min_version: 't', finish_criteria: 'c', est_minutes: 45, optional: false,
  position: 0, state: 'planned', duration_basis: 'estimated',
})
const STRUCTURE = {
  structure_version: 3,
  stations: [{ id: 's1', title: 'Basics', project_title: 'CLI', project_description: '', position: 0,
    missions: [mission('m1', 'Python'), mission('m2', 'Embeddings')] }],
}
const PLAN = {
  id: 'p1', version: 1, start_date: '2027-01-04', finish_date: '2027-01-09', total_minutes: 180, session_count: 6,
  first_session: { date: '2027-01-04', start_local: '20:00', intention: 'After dinner, at 8:00 pm, I will study at my desk' },
}

function backend(estimate: (body: unknown) => unknown = () => ESTIMATE, accept: () => unknown = () => PLAN) {
  return fakeBackend({
    'GET /roadmaps/{id}/policy': () => POLICY,
    'POST /roadmaps/{id}/estimate': estimate,
    'PUT /roadmaps/{id}/policy': (b) => ({ ...POLICY, ...(b as object) }),
    'GET /roadmaps/{id}/structure': () => STRUCTURE,
    'PUT /roadmaps/{id}/structure': () => STRUCTURE,
    'PATCH /roadmaps/{id}': (b) => b,
    'POST /roadmaps/{id}/accept': accept,
  })
}
const show = (b: ReturnType<typeof backend>) => renderWithApi(<Estimate roadmapId="r1" />, b.api)

afterEach(() => vi.useRealTimers())

describe('wizard step 5: a rough but honest finish date (T068, US5, RA-3, RM-7)', () => {
  it('shows the finish date, the weekly load, and says it is an estimate (US5-1)', async () => {
    show(backend())
    expect(await screen.findByRole('heading', { name: /finish around sat 9 jan 2027/i })).toBeInTheDocument()
    expect(screen.getByText('estimated')).toBeInTheDocument()
    expect(screen.getByText(/about 3 h 30 min a week/i)).toBeInTheDocument()
    expect(screen.getByText(/6 study days · 3 h in all/i)).toBeInTheDocument()
  })

  it('previews the first 14 days, naming each day’s missions', async () => {
    show(backend())
    const preview = await screen.findByRole('list', { name: /first two weeks/i })
    const rows = within(preview).getAllByRole('listitem')
    expect(rows).toHaveLength(14)
    expect(rows[0]).toHaveTextContent(/mon 4 jan.*python.*30 min/i)
    expect(rows[13]).toHaveTextContent(/rest/i)
  })

  it('says plainly when the target date is missed, and offers up to 3 fixes with their dates (US5-2)', async () => {
    show(backend(() => LATE))
    expect(await screen.findByText(/that's after your target date, thu 7 jan/i)).toBeInTheDocument()
    const fixes = screen.getByRole('group', { name: /ways to finish sooner/i })
    const buttons = within(fixes).getAllByRole('button')
    expect(buttons).toHaveLength(3)
    expect(buttons[0]).toHaveTextContent(/\+15 min on working days.*thu 7 jan/i)
  })

  it('confirms when the target date is met', async () => {
    show(backend(() => ({ ...ESTIMATE, target_date: '2027-01-20', achievable: true })))
    expect(await screen.findByText(/you'll make your target date, wed 20 jan/i)).toBeInTheDocument()
    expect(screen.queryByRole('group', { name: /ways to finish sooner/i })).not.toBeInTheDocument()
  })

  it('applies a fix in one tap: a policy change is saved', async () => {
    const b = backend(() => LATE)
    show(b)
    await userEvent.click(await screen.findByRole('button', { name: /\+15 min on working days/i }))
    await waitFor(() => expect(b.calledWith('PUT', '/roadmaps/r1/policy')).toHaveLength(1))
    expect(b.calledWith('PUT', '/roadmaps/r1/policy')[0].body).toEqual({ working_target_min: 45 })
  })

  it('applies a fix in one tap: missions are marked optional, keeping everything else', async () => {
    const b = backend(() => LATE)
    show(b)
    await userEvent.click(await screen.findByRole('button', { name: /mark “embeddings” optional/i }))
    await waitFor(() => expect(b.calledWith('PUT', '/roadmaps/r1/structure')).toHaveLength(1))
    const body = b.calledWith('PUT', '/roadmaps/r1/structure')[0].body as typeof STRUCTURE
    expect(body.structure_version).toBe(3)
    expect(body.stations[0].missions.map((m) => [m.id, m.optional])).toEqual([['m1', false], ['m2', true]])
  })

  it('applies a fix in one tap: the target date moves', async () => {
    const b = backend(() => LATE)
    show(b)
    await userEvent.click(await screen.findByRole('button', { name: /move the target date/i }))
    await waitFor(() => expect(b.calledWith('PATCH', '/roadmaps/r1')).toHaveLength(1))
    expect(b.calledWith('PATCH', '/roadmaps/r1')[0].body).toEqual({ target_date: '2027-01-09' })
  })

  it('updates live as targets change, waiting until typing stops, and saves nothing until asked', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    const b = backend((body) => ((body as { working_target_min?: number })?.working_target_min === 60
      ? { ...ESTIMATE, finish_date: '2027-01-06' } : ESTIMATE))
    show(b)
    const working = await screen.findByLabelText(/minutes on a working day/i)
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime })
    await user.clear(working)
    await user.type(working, '60')
    expect(b.calledWith('POST', '/roadmaps/r1/estimate')).toHaveLength(1) // not yet: still typing
    await act(async () => { vi.advanceTimersByTime(500) })
    expect(await screen.findByRole('heading', { name: /finish around wed 6 jan/i })).toBeInTheDocument()
    expect(b.calledWith('POST', '/roadmaps/r1/estimate').at(-1)!.body).toMatchObject({ working_target_min: 60 })
    expect(b.calledWith('PUT', '/roadmaps/r1/policy')).toHaveLength(0)
    await user.click(screen.getByRole('button', { name: /keep these targets/i }))
    await waitFor(() => expect(b.calledWith('PUT', '/roadmaps/r1/policy')).toHaveLength(1))
  })

  it('accepts the plan and names the first session (US5-4)', async () => {
    const b = backend()
    show(b)
    await userEvent.click(await screen.findByRole('button', { name: /accept this plan/i }))
    expect(await screen.findByRole('status')).toHaveTextContent(
      /plan accepted\. first session: mon 4 jan\. after dinner, at 8:00 pm, i will study at my desk/i)
    expect(b.calledWith('POST', '/roadmaps/r1/accept')).toHaveLength(1)
  })

  it('lists what is missing when the plan cannot be accepted yet', async () => {
    show(backend(undefined, () => problem(409, { reasons: ['Review and save your plan rules (step 4).'] })))
    await userEvent.click(await screen.findByRole('button', { name: /accept this plan/i }))
    expect(await screen.findByRole('alert')).toHaveTextContent(/review and save your plan rules/i)
  })

  it('explains when there is nothing to estimate yet', async () => {
    show(backend(() => problem(409, { reasons: ['Confirm at least one study slot (step 1).'] })))
    expect(await screen.findByRole('alert')).toHaveTextContent(/confirm at least one study slot/i)
    expect(screen.queryByRole('button', { name: /accept this plan/i })).not.toBeInTheDocument()
  })
})

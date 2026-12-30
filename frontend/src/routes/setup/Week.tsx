import { useQuery } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { useApi } from '../../api/ApiProvider'
import type { components } from '../../api/schema'
import { DAY_NAMES, mondayOf } from '../../lib/days'
import './setup.css'

type LearnerType = 'professional' | 'student' | 'both'
type Availability = components['schemas']['Availability']
type Learner = components['schemas']['Learner']
type OfficeWeek = { days: number[]; start: string; end: string }
type CommitmentRow = { weekday: number; start: string; end: string; label: string }

const blankWeek = (): OfficeWeek => ({ days: [], start: '09:00', end: '17:00' })
const detectedZone = () => Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC'
const toggle = (list: number[], d: number) =>
  list.includes(d) ? list.filter((x) => x !== d) : [...list, d].sort((a, b) => a - b)

function DayPicker({ legend, value, onChange, only }: {
  legend: string
  value: number[]
  onChange: (days: number[]) => void
  only?: number[]
}) {
  return (
    <fieldset className="days" aria-label={legend}>
      <legend>{legend}</legend>
      {DAY_NAMES.map((name, d) =>
        only && !only.includes(d) ? null : (
          <label key={name} className={value.includes(d) ? 'chip is-on' : 'chip'}>
            <input type="checkbox" checked={value.includes(d)} onChange={() => onChange(toggle(value, d))} />
            {name}
          </label>
        ),
      )}
    </fieldset>
  )
}

/** What the form starts from: the saved profile and week, or the defaults for a new learner. */
function initialFrom(p: Learner | undefined, a: Availability | undefined) {
  const blocks = a?.version ? (a.work_blocks ?? []) : []
  const late = blocks.filter((b) => b.late_until_local)
  return {
    learnerType: (p?.learner_type as LearnerType | null | undefined) ?? null,
    tz: p?.tz && p.tz !== 'UTC' ? p.tz : detectedZone(),
    wake: p?.wake_local ?? '07:00',
    quiet: p?.quiet_start_local ?? '22:30',
    gap: p?.after_work_gap_min ?? 30,
    patternWeeks: a?.version ? (a.pattern_weeks ?? 1) : 1,
    weeks: [0, 1, 2, 3].map((w) => {
      const mine = blocks.filter((b) => b.week_index === w)
      return mine.length
        ? { days: mine.map((b) => b.weekday), start: mine[0].start_local, end: mine[0].end_local }
        : blankWeek()
    }),
    commute: blocks[0]?.commute_after_min ?? 0,
    lateDays: [...new Set(late.map((b) => b.weekday))],
    lateUntil: late[0]?.late_until_local ?? '20:00',
    commitments: (a?.version ? (a.commitments ?? []) : []).map((c) => ({
      weekday: c.weekday, start: c.start_local, end: c.end_local, label: c.label ?? '',
    })),
  }
}

/** Wizard step 1 (US1): a tentative week. Only the questions that fit the learner type are asked. */
export function Week({ onDone }: { onDone: () => void }) {
  const api = useApi()
  const me = useQuery({ queryKey: ['me'], queryFn: async () => (await api.GET('/me')).data })
  const saved = useQuery({ queryKey: ['availability'], queryFn: async () => (await api.GET('/availability')).data })
  // Wait for what is saved, so the form starts from it and a late load never overwrites typing.
  if (me.isPending || saved.isPending) return <p aria-busy="true">Loading your week…</p>
  return <WeekForm onDone={onDone} saved={saved.data} init={initialFrom(me.data, saved.data)} />
}

function WeekForm({ onDone, saved, init }: {
  onDone: () => void
  saved: Availability | undefined
  init: ReturnType<typeof initialFrom>
}) {
  const api = useApi()
  const [learnerType, setLearnerType] = useState<LearnerType | null>(init.learnerType)
  const [tz, setTz] = useState(init.tz)
  const [patternWeeks, setPatternWeeks] = useState(init.patternWeeks)
  const [weeks, setWeeks] = useState<OfficeWeek[]>(init.weeks)
  const [commute, setCommute] = useState(init.commute)
  const [lateDays, setLateDays] = useState<number[]>(init.lateDays)
  const [lateUntil, setLateUntil] = useState(init.lateUntil)
  const [commitments, setCommitments] = useState<CommitmentRow[]>(init.commitments)
  const [wake, setWake] = useState(init.wake)
  const [quiet, setQuiet] = useState(init.quiet)
  const [gap, setGap] = useState(init.gap)
  const [saving, setSaving] = useState(false)

  const asksOffice = learnerType === 'professional' || learnerType === 'both'
  const officeDays = [...new Set(weeks.slice(0, patternWeeks).flatMap((w) => w.days))].sort()
  const setWeek = (i: number, patch: Partial<OfficeWeek>) =>
    setWeeks((all) => all.map((w, j) => (j === i ? { ...w, ...patch } : w)))
  const setCommitment = (i: number, patch: Partial<CommitmentRow>) =>
    setCommitments((all) => all.map((c, j) => (j === i ? { ...c, ...patch } : c)))

  async function save(e: FormEvent) {
    e.preventDefault()
    if (!learnerType) return
    setSaving(true)
    try {
      const profile = await api.PUT('/me', {
        body: { learner_type: learnerType, tz, wake_local: wake, quiet_start_local: quiet, after_work_gap_min: gap },
      })
      if (profile.error || !profile.response.ok) return
      const work_blocks = asksOffice
        ? weeks.slice(0, patternWeeks).flatMap((w, week_index) =>
            w.days.map((weekday) => ({
              week_index, weekday, start_local: w.start, end_local: w.end,
              commute_before_min: commute, commute_after_min: commute,
              late_until_local: lateDays.includes(weekday) ? lateUntil : null,
            })),
          )
        : []
      const week = await api.PUT('/availability', {
        body: {
          pattern_weeks: asksOffice ? patternWeeks : 1,
          pattern_anchor: saved?.pattern_anchor ?? mondayOf(new Date()),
          work_blocks,
          commitments: commitments.map((c) => ({
            week_index: null, weekday: c.weekday, start_local: c.start, end_local: c.end,
            label: c.label.trim() || null,
          })),
        },
      })
      if (!week.error && week.response.ok) onDone()
    } finally {
      setSaving(false)
    }
  }

  return (
    <form className="setup" onSubmit={save}>
      <h1>Your week</h1>
      <p className="setup__hint">A rough week is enough. You can change it any day later.</p>

      <fieldset className="setup__group">
        <legend>Which fits you?</legend>
        {(['professional', 'student', 'both'] as const).map((t) => (
          <label key={t} className="radio">
            <input type="radio" name="learner-type" checked={learnerType === t} onChange={() => setLearnerType(t)} />
            {t === 'professional' ? 'Professional (I work)' : t === 'student' ? 'Student' : 'Both: I work and study'}
          </label>
        ))}
      </fieldset>

      {learnerType && (
        <>
          {asksOffice && (
            <section className="setup__group">
              <h2>Work</h2>
              <label className="field">
                My schedule repeats every
                <select value={patternWeeks} onChange={(e) => setPatternWeeks(Number(e.target.value))}>
                  {[1, 2, 3, 4].map((n) => <option key={n} value={n}>{n === 1 ? '1 week' : `${n} weeks`}</option>)}
                </select>
              </label>
              {weeks.slice(0, patternWeeks).map((w, i) => {
                const suffix = patternWeeks > 1 ? `, week ${i + 1}` : ''
                return (
                  <div key={i} className="setup__week">
                    <DayPicker legend={`Office days${suffix}`} value={w.days} onChange={(days) => setWeek(i, { days })} />
                    <div className="row">
                      <label className="field">Office starts{suffix}
                        <input type="time" value={w.start} onChange={(e) => setWeek(i, { start: e.target.value })} />
                      </label>
                      <label className="field">Office ends{suffix}
                        <input type="time" value={w.end} onChange={(e) => setWeek(i, { end: e.target.value })} />
                      </label>
                    </div>
                  </div>
                )
              })}
              <label className="field">Commute (minutes each way)
                <input type="number" min={0} max={360} inputMode="numeric" value={commute}
                  onChange={(e) => setCommute(Number(e.target.value) || 0)} />
              </label>
              {officeDays.length > 0 && (
                <>
                  <DayPicker legend="Late days (I regularly stay late)" value={lateDays} onChange={setLateDays} only={officeDays} />
                  {lateDays.length > 0 && (
                    <label className="field">Late until
                      <input type="time" value={lateUntil} onChange={(e) => setLateUntil(e.target.value)} />
                    </label>
                  )}
                </>
              )}
            </section>
          )}

          <section className="setup__group">
            <h2>Fixed commitments</h2>
            <p className="setup__hint">Gym, classes, family time. A name is optional: you never have to say why.</p>
            {commitments.map((c, i) => (
              <div key={i} className="row commitment">
                <label className="field">Day
                  <select value={c.weekday} onChange={(e) => setCommitment(i, { weekday: Number(e.target.value) })}>
                    {DAY_NAMES.map((n, d) => <option key={n} value={d}>{n}</option>)}
                  </select>
                </label>
                <label className="field">From
                  <input type="time" value={c.start} onChange={(e) => setCommitment(i, { start: e.target.value })} />
                </label>
                <label className="field">To
                  <input type="time" value={c.end} onChange={(e) => setCommitment(i, { end: e.target.value })} />
                </label>
                <label className="field">Name (optional)
                  <input value={c.label} maxLength={60} onChange={(e) => setCommitment(i, { label: e.target.value })} />
                </label>
                <button type="button" className="link" onClick={() => setCommitments((all) => all.filter((_, j) => j !== i))}>
                  Delete
                </button>
              </div>
            ))}
            <button type="button" className="secondary"
              onClick={() => setCommitments((all) => [...all, { weekday: 0, start: '07:00', end: '08:00', label: '' }])}>
              Add a commitment
            </button>
          </section>

          <section className="setup__group">
            <h2>Your day</h2>
            <div className="row">
              <label className="field">Wake up
                <input type="time" value={wake} onChange={(e) => setWake(e.target.value)} />
              </label>
              <label className="field">Quiet from (no nudges)
                <input type="time" value={quiet} onChange={(e) => setQuiet(e.target.value)} />
              </label>
            </div>
            {asksOffice && (
              <label className="field">Break after getting home (minutes)
                <input type="number" min={0} max={240} inputMode="numeric" value={gap}
                  onChange={(e) => setGap(Number(e.target.value) || 0)} />
              </label>
            )}
            <label className="field">Time zone
              <input value={tz} onChange={(e) => setTz(e.target.value.trim())} autoComplete="off" />
            </label>
          </section>
        </>
      )}

      <button type="submit" className="primary" disabled={!learnerType || saving}>
        {saving ? 'Saving…' : 'Save my week'}
      </button>
    </form>
  )
}

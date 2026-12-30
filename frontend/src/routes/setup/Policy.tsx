import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { useApi } from '../../api/ApiProvider'
import type { components } from '../../api/schema'
import { formatDays } from '../../lib/days'
import { streakSentence, type SkipPeriod, type StreakRule } from '../../lib/streak'
import { RoadmapHeader } from '../../components/RoadmapHeader'
import './setup.css'

type Saved = components['schemas']['Policy']
type Values = {
  working_target_min: number
  free_target_min: number
  skip_allowance: number
  skip_period: SkipPeriod
  streak_rule: StreakRule
  quiz_floor: boolean
  learning_factor: number
  assume_skips_used: boolean
}
type Section = 'targets' | 'slots' | 'skips' | 'streak' | 'quiz' | 'time'
const SECTIONS: Section[] = ['targets', 'slots', 'skips', 'streak', 'quiz', 'time']

const RULES: { value: StreakRule; label: string }[] = [
  { value: 'a_allowance_holds', label: 'Skips within the allowance keep the streak going' },
  { value: 'b_every_miss_resets', label: 'Every miss restarts the streak (skips are a planning budget only)' },
  { value: 'c_no_allowance', label: 'No skips: every miss restarts the streak' },
]

const valuesOf = (p: Saved): Values => ({
  working_target_min: p.working_target_min ?? 30,
  free_target_min: p.free_target_min ?? 60,
  skip_allowance: p.skip_allowance ?? 2,
  skip_period: p.skip_period ?? 'month',
  streak_rule: p.streak_rule ?? 'a_allowance_holds',
  quiz_floor: p.quiz_floor ?? false,
  learning_factor: p.learning_factor ?? 1.5,
  assume_skips_used: p.assume_skips_used ?? true,
})

/** Wizard step 4 (US4): the learner's own rules for this roadmap. Each setting is reviewed and confirmed. */
export function Policy({ roadmapId }: { roadmapId: string }) {
  const api = useApi()
  const policy = useQuery({
    queryKey: ['policy', roadmapId],
    queryFn: async () => (await api.GET('/roadmaps/{id}/policy', { params: { path: { id: roadmapId } } })).data,
  })
  const slots = useQuery({ queryKey: ['slots'], queryFn: async () => (await api.GET('/slots')).data ?? [] })
  if (policy.isPending || slots.isPending || !policy.data) return <p aria-busy="true">Loading your plan rules…</p>
  return (
    <PolicyForm
      key={roadmapId}
      roadmapId={roadmapId}
      initial={valuesOf(policy.data)}
      alreadySaved={(policy.data.version ?? 0) > 0}
      slots={(slots.data ?? [])
        .filter((s) => s.state === 'confirmed')
        .sort((a, b) => Math.min(...(a.weekdays ?? [7])) - Math.min(...(b.weekdays ?? [7])))}
    />
  )
}

function Card({ id, title, confirmed, onConfirm, children }: {
  id: Section
  title: string
  confirmed: boolean
  onConfirm: (on: boolean) => void
  children: ReactNode
}) {
  return (
    <section role="group" aria-labelledby={`policy-${id}`} className="setup__group">
      <h2 id={`policy-${id}`}>{title}</h2>
      {children}
      <label className="radio confirm">
        <input type="checkbox" checked={confirmed} aria-label="Looks right" onChange={(e) => onConfirm(e.target.checked)} />
        Looks right
      </label>
    </section>
  )
}

function PolicyForm({ roadmapId, initial, alreadySaved, slots }: {
  roadmapId: string
  initial: Values
  alreadySaved: boolean
  slots: components['schemas']['Slot'][]
}) {
  const api = useApi()
  const queryClient = useQueryClient()
  const [v, setV] = useState<Values>(initial)
  const [confirmed, setConfirmed] = useState<Set<Section>>(new Set(alreadySaved ? SECTIONS : []))
  const [errors, setErrors] = useState<string[]>([])
  const [savedNow, setSavedNow] = useState(false)
  const [saving, setSaving] = useState(false)

  const mark = (s: Section, on = true) =>
    setConfirmed((all) => {
      const next = new Set(all)
      if (on) next.add(s)
      else next.delete(s)
      return next
    })
  /** Changing a setting means it was reviewed. */
  const change = (s: Section, patch: Partial<Values>) => {
    setV((old) => ({ ...old, ...patch }))
    mark(s)
    setSavedNow(false)
  }
  const card = (id: Section, title: string, children: ReactNode) => (
    <Card id={id} title={title} confirmed={confirmed.has(id)} onConfirm={(on) => mark(id, on)}>{children}</Card>
  )
  const noSkips = v.streak_rule === 'c_no_allowance'
  const skips = noSkips ? 0 : v.skip_allowance
  const allConfirmed = SECTIONS.every((s) => confirmed.has(s))

  async function save() {
    setSaving(true)
    setErrors([])
    try {
      const body = { ...v, skip_allowance: skips }
      const { data, error } = await api.PUT('/roadmaps/{id}/policy', { params: { path: { id: roadmapId } }, body })
      if (data) {
        setSavedNow(true)
        queryClient.setQueryData(['policy', roadmapId], data)
      } else {
        setErrors((error as { errors?: string[] } | undefined)?.errors ?? [])
      }
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="setup">
      <RoadmapHeader roadmapId={roadmapId} />
      <h1>Your plan rules</h1>
      <p className="setup__hint">These are your rules for this roadmap. Check each one, change what doesn&rsquo;t fit, then save.</p>

      {card('targets', 'Daily targets', (
        <div className="row">
          <label className="field">On a working day (minutes)
            <input type="number" min={10} max={240} value={v.working_target_min}
              onChange={(e) => change('targets', { working_target_min: Number(e.target.value) })} />
          </label>
          <label className="field">On a free day (minutes)
            <input type="number" min={10} max={240} value={v.free_target_min}
              onChange={(e) => change('targets', { free_target_min: Number(e.target.value) })} />
          </label>
        </div>
      ))}

      {card('slots', 'Your study slots', (
        <>
          {slots.length === 0 ? (
            <p className="warn">No study slots yet. The plan needs at least one.</p>
          ) : (
            <ul className="slot-list">
              {slots.map((s) => (
                <li key={s.id}>
                  <strong>{formatDays(s.weekdays ?? [])}{s.week_index != null ? `, week ${s.week_index + 1}` : ''}</strong>
                  {' · '}<span>{s.intention}</span>
                </li>
              ))}
            </ul>
          )}
          <p className="setup__hint">Each day uses its own slot. <Link to="/setup/slots">Change slots</Link></p>
        </>
      ))}

      {card('skips', 'Skips', (
        <div className="row">
          <label className="field">How many skips
            <input type="number" min={0} value={skips} disabled={noSkips}
              onChange={(e) => change('skips', { skip_allowance: Number(e.target.value) })} />
          </label>
          <label className="field">Per
            <select value={v.skip_period} disabled={noSkips}
              onChange={(e) => change('skips', { skip_period: e.target.value as SkipPeriod })}>
              <option value="week">week</option>
              <option value="month">month</option>
              <option value="roadmap">whole roadmap</option>
            </select>
          </label>
        </div>
      ))}

      {card('streak', 'Streak rule', (
        <>
          {RULES.map((r) => (
            <label key={r.value} className="radio">
              <input type="radio" name="streak_rule" checked={v.streak_rule === r.value}
                onChange={() => change('streak', { streak_rule: r.value })} />
              {r.label}
            </label>
          ))}
          <p className="sentence" aria-live="polite">{streakSentence(v.streak_rule, skips, v.skip_period)}</p>
        </>
      ))}

      {card('quiz', 'Quiz floor', (
        <label className="radio">
          <input type="checkbox" checked={v.quiz_floor} onChange={(e) => change('quiz', { quiz_floor: e.target.checked })} />
          Offer a 5-minute quiz on days you can&rsquo;t study
        </label>
      ))}

      {card('time', 'Learning time', (
        <>
          <label className="field">Courses and videos take this many times their length to learn
            <input type="number" min={1} max={3} step={0.1} value={v.learning_factor}
              onChange={(e) => change('time', { learning_factor: Number(e.target.value) })} />
          </label>
          <label className="radio">
            <input type="checkbox" checked={v.assume_skips_used}
              onChange={(e) => change('time', { assume_skips_used: e.target.checked })} />
            Plan as if I use my skips (a more realistic finish date)
          </label>
        </>
      ))}

      {errors.length > 0 && (
        <div className="card" role="alert">
          <h2>A few things to fix</h2>
          <ul>{errors.map((e) => <li key={e}>{e}</li>)}</ul>
        </div>
      )}
      {savedNow && <p role="status" className="setup__hint">Saved.</p>}
      {(savedNow || alreadySaved) && (
        <p><Link to={`/setup/estimate/${roadmapId}`}>Next: your finish date</Link></p>
      )}
      {!allConfirmed && <p className="setup__hint">Tick &ldquo;Looks right&rdquo; on each setting to save.</p>}
      <button type="button" className="primary" disabled={!allConfirmed || saving} onClick={save}>Save my plan rules</button>
    </div>
  )
}

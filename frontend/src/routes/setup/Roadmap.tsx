import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { useApi } from '../../api/ApiProvider'
import type { components } from '../../api/schema'
import './setup.css'

type Kind = 'technical' | 'other'
type Saved = components['schemas']['Roadmap']

const MAX_RAW = 50_000
const blank = (s: string) => s.trim() === ''
/** Optional text goes as typed; a blank answer is "not given", never an answer (MO-1). */
const given = (s: string) => (blank(s) ? null : s)

const KIND_HINT: Record<Kind, string> = {
  technical: 'Default: the quiz floor is on, a 5-minute quiz on days you can\u2019t study. You can change it in your plan.',
  other: 'Default: the quiz floor is off. You can change it in your plan.',
}

/** Wizard step 2 (US2): what I'm learning, my goal, and my why. Also edits a saved roadmap. */
export function Roadmap({ roadmapId, onSaved }: { roadmapId?: string; onSaved: (id: string) => void }) {
  const api = useApi()
  const saved = useQuery({
    queryKey: ['roadmap', roadmapId],
    enabled: Boolean(roadmapId),
    queryFn: async () =>
      (await api.GET('/roadmaps/{id}', { params: { path: { id: roadmapId! } } })).data,
  })
  // Wait for what is saved, so the form starts from it and a late load never overwrites typing.
  if (roadmapId && saved.isPending) return <p aria-busy="true">Loading your roadmap…</p>
  return <RoadmapForm roadmapId={roadmapId} initial={saved.data} onSaved={onSaved} />
}

function RoadmapForm({ roadmapId, initial: r, onSaved }: {
  roadmapId?: string
  initial?: Saved
  onSaved: (id: string) => void
}) {
  const api = useApi()
  const queryClient = useQueryClient()
  const [goal, setGoal] = useState(r?.goal ?? '')
  const [raw, setRaw] = useState(r?.raw_input ?? '')
  const [kind, setKind] = useState<Kind | null>(r?.kind ?? null)
  const [why, setWhy] = useState(r?.why ?? '')
  const [identity, setIdentity] = useState(r?.identity_statement ?? '')
  const [title, setTitle] = useState(r?.title ?? '')
  const [skills, setSkills] = useState(r?.skills ?? '')
  const [background, setBackground] = useState(r?.background ?? '')
  const [interests, setInterests] = useState(r?.interests ?? '')
  const [budget, setBudget] = useState(r?.budget_amount == null ? '' : String(r.budget_amount))
  const [currency, setCurrency] = useState(r?.budget_currency ?? 'USD')
  const [target, setTarget] = useState(r?.target_date ?? '')
  const [saving, setSaving] = useState(false)

  const ready = !blank(goal) && !blank(raw) && kind !== null && !saving

  async function save(e: FormEvent) {
    e.preventDefault()
    if (!ready || !kind) return
    const amount = blank(budget) ? null : Number(budget)
    const body = {
      goal, raw_input: raw, kind,
      why: given(why), identity_statement: given(identity),
      title: given(title), skills: given(skills), background: given(background), interests: given(interests),
      budget_amount: amount, budget_currency: amount === null ? null : currency.toUpperCase(),
      target_date: target || null,
    }
    setSaving(true)
    try {
      const { data } = roadmapId
        ? await api.PATCH('/roadmaps/{id}', { params: { path: { id: roadmapId } }, body })
        : await api.POST('/roadmaps', { body })
      if (data) {
        queryClient.setQueryData(['roadmap', data.id], data)
        // Move on first: refreshing the list first let step 2 redirect to the draft and drop
        // the move to step 3 (found by the full-stack e2e).
        onSaved(data.id)
        void queryClient.invalidateQueries({ queryKey: ['roadmaps'] })
      }
    } finally {
      setSaving(false)
    }
  }

  return (
    <form className="setup" onSubmit={save}>
      <h1>What are you learning?</h1>
      <p className="setup__hint">Bring it as it is. I&rsquo;ll help you break it down next.</p>

      <section className="setup__group">
        <label className="field">
          Your goal: what do you want to be able to do?
          <input value={goal} onChange={(e) => setGoal(e.target.value)} maxLength={500} required
            placeholder="e.g. ship an AI feature at work" />
        </label>
        <label className="field">
          Your roadmap: paste text, links or both
          <textarea value={raw} onChange={(e) => setRaw(e.target.value)} maxLength={MAX_RAW} rows={10} required
            aria-describedby="raw-count" placeholder="A course list, a syllabus, a set of links…" />
        </label>
        <p id="raw-count" className="setup__hint">
          {raw.length.toLocaleString('en')} / {MAX_RAW.toLocaleString('en')}
        </p>
      </section>

      <fieldset className="setup__group">
        <legend>What kind of learning is it?</legend>
        <label className="radio">
          <input type="radio" name="kind" checked={kind === 'technical'} onChange={() => setKind('technical')} />
          Technical (code, tools, engineering)
        </label>
        <label className="radio">
          <input type="radio" name="kind" checked={kind === 'other'} onChange={() => setKind('other')} />
          Other (anything else)
        </label>
        {kind && <p className="setup__hint">{KIND_HINT[kind]}</p>}
      </fieldset>

      <section className="setup__group">
        <h2>Your why (optional)</h2>
        <label className="field">
          Why does this matter to you?
          <textarea value={why} onChange={(e) => setWhy(e.target.value)} maxLength={2000} rows={3} />
        </label>
        <label className="field">
          I&rsquo;m becoming…
          <input value={identity} onChange={(e) => setIdentity(e.target.value)} maxLength={300}
            placeholder="e.g. an AI engineer who ships" />
        </label>
        <p className="setup__hint">Skip these if you like, and add them any time.</p>
      </section>

      <details className="setup__group">
        <summary>More about you (optional)</summary>
        <label className="field">Name for this roadmap
          <input value={title} onChange={(e) => setTitle(e.target.value)} maxLength={200} />
        </label>
        <label className="field">What you already know
          <textarea value={skills} onChange={(e) => setSkills(e.target.value)} maxLength={2000} rows={2} />
        </label>
        <label className="field">Your background
          <textarea value={background} onChange={(e) => setBackground(e.target.value)} maxLength={2000} rows={2} />
        </label>
        <label className="field">What interests you most
          <textarea value={interests} onChange={(e) => setInterests(e.target.value)} maxLength={2000} rows={2} />
        </label>
        <div className="row">
          <label className="field">Budget for courses
            <input type="number" min={0} step="0.01" inputMode="decimal" value={budget}
              onChange={(e) => setBudget(e.target.value)} />
          </label>
          <label className="field">Currency
            <input value={currency} onChange={(e) => setCurrency(e.target.value.toUpperCase())}
              maxLength={3} pattern="[A-Za-z]{3}" size={4} />
          </label>
        </div>
        <label className="field">Target date
          <input type="date" value={target} onChange={(e) => setTarget(e.target.value)} />
        </label>
      </details>

      <button type="submit" className="primary" disabled={!ready}>
        {roadmapId ? 'Save changes' : 'Save and continue'}
      </button>
    </form>
  )
}

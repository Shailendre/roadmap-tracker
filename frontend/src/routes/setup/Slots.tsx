import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useApi } from '../../api/ApiProvider'
import type { components } from '../../api/schema'
import { formatDays } from '../../lib/days'
import { intention } from '../../lib/intention'
import './setup.css'

type Slot = components['schemas']['Slot']
type Draft = { start: string; cue: string; place: string }

function title(s: Slot) {
  const kind = s.day_type === 'working' ? 'Working days' : 'Free days'
  const week = s.week_index == null ? '' : ` (week ${s.week_index + 1})`
  return `${kind} · ${formatDays(s.weekdays ?? [])}${week}`
}

/** Wizard step 2 (US1-4, US1-5): keep suggested slots as "After ⟨cue⟩, at ⟨time⟩, I will study at ⟨place⟩". */
export function Slots() {
  const api = useApi()
  const qc = useQueryClient()
  const suggestions = useQuery({
    queryKey: ['slot-suggestions'],
    queryFn: async () => (await api.POST('/availability/suggest-slots')).data ?? [],
  })
  const kept = useQuery({ queryKey: ['slots'], queryFn: async () => (await api.GET('/slots')).data ?? [] })
  const [drafts, setDrafts] = useState<Record<number, Draft>>({})
  const [hidden, setHidden] = useState<number[]>([])

  const keep = useMutation({
    mutationFn: async ({ i, s, d }: { i: number; s: Slot; d: Draft }) => {
      const r = await api.POST('/slots', {
        body: {
          day_type: s.day_type, weekdays: s.weekdays, week_index: s.week_index ?? null,
          start_local: d.start, length_min: s.length_min,
          cue: d.cue.trim() || null, place: d.place.trim() || null, state: 'confirmed',
        },
      })
      if (r.error || !r.response.ok) throw new Error('not kept')
      return i
    },
    onSuccess: (i) => {
      setHidden((h) => [...h, i])
      void qc.invalidateQueries({ queryKey: ['slots'] })
    },
  })
  const retire = useMutation({
    mutationFn: async (id: string) => {
      await api.PATCH('/slots/{id}', { params: { path: { id } }, body: { state: 'retired' } })
    },
    onSuccess: () => void qc.invalidateQueries({ queryKey: ['slots'] }),
  })

  const draft = (i: number, s: Slot): Draft => drafts[i] ?? { start: s.start_local ?? '', cue: '', place: '' }
  const edit = (i: number, s: Slot, patch: Partial<Draft>) =>
    setDrafts((all) => ({ ...all, [i]: { ...draft(i, s), ...patch } }))

  return (
    <section className="setup">
      <h1>When will you study?</h1>
      <p className="setup__hint">Only slots you keep are used for your plan. Move a time if it doesn't suit you.</p>

      {suggestions.isPending && <p aria-busy="true">Finding free time…</p>}
      {(suggestions.data ?? []).map((s, i) => {
        if (hidden.includes(i)) return null
        const d = draft(i, s)
        return (
          <article key={i} className="card">
            <h2>{title(s)}</h2>
            <p className="setup__hint">{s.length_min} min</p>
            {s.short && (
              <p className="warn">Only {s.length_min} min fit on these days. You can keep it, or change your week.</p>
            )}
            <div className="row">
              <label className="field">Time
                <input type="time" value={d.start} onChange={(e) => edit(i, s, { start: e.target.value })} />
              </label>
              <label className="field">After… (optional)
                <input value={d.cue} maxLength={120} placeholder="e.g. dinner" onChange={(e) => edit(i, s, { cue: e.target.value })} />
              </label>
              <label className="field">Where (optional)
                <input value={d.place} maxLength={120} placeholder="e.g. at my desk" onChange={(e) => edit(i, s, { place: e.target.value })} />
              </label>
            </div>
            <p className="intention">{intention(d.cue || null, d.start || '00:00', d.place || null)}</p>
            <div className="row">
              <button type="button" className="primary" disabled={!d.start || keep.isPending}
                onClick={() => keep.mutate({ i, s, d })}>
                Keep this slot
              </button>
              <button type="button" className="link" onClick={() => setHidden((h) => [...h, i])}>
                Not this one
              </button>
            </div>
          </article>
        )
      })}

      {(kept.data ?? []).length > 0 && (
        <>
          <h2>Your slots</h2>
          <ul className="kept">
            {(kept.data ?? []).map((s) => (
              <li key={s.id}>
                <span>{s.intention}</span>
                <span className="setup__hint"> · {title(s)}, {s.length_min} min</span>
                <button type="button" className="link" onClick={() => s.id && retire.mutate(s.id)}>Remove</button>
              </li>
            ))}
          </ul>
          <Link to="/setup/roadmap" className="primary">Next: your roadmap</Link>
        </>
      )}
    </section>
  )
}

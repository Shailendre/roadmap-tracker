import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useApi } from '../../api/ApiProvider'
import { RoadmapHeader } from '../../components/RoadmapHeader'
import './setup.css'

type Tone = 'gentle' | 'balanced' | 'strict'
type Suggestion = { name: string; reason: string }

const TONES: { value: Tone; label: string; sample: string }[] = [
  { value: 'gentle', label: 'Gentle', sample: 'No rush. Ten minutes still counts.' },
  { value: 'balanced', label: 'Balanced', sample: 'Your 8 pm session is up. Ten minutes is enough to keep going.' },
  { value: 'strict', label: 'Strict', sample: 'It’s 8 pm. Start now: the 10-minute version if that’s all you have.' },
]

/** Wizard step 6 (US6): three suggested names or type your own, and a tone (IN-1, IN-5). */
export function Instructor({ roadmapId }: { roadmapId: string }) {
  const api = useApi()
  const path = { params: { path: { id: roadmapId } } }
  const current = useQuery({
    queryKey: ['instructor', roadmapId],
    queryFn: async () => (await api.GET('/roadmaps/{id}/instructor', path)).data,
  })
  const ideas = useQuery({
    queryKey: ['instructor-names', roadmapId],
    staleTime: Infinity,
    queryFn: async () => {
      const { data } = await api.POST('/roadmaps/{id}/instructor/suggestions', path)
      return data?.suggestions ?? null // null: no AI this time, type a name
    },
  })
  if (current.isPending || ideas.isPending || !current.data) return <p aria-busy="true">Finding a few names…</p>
  return (
    <InstructorForm
      roadmapId={roadmapId}
      ideas={ideas.data ?? null}
      initialName={current.data.name ?? ''}
      initialTone={current.data.tone ?? 'balanced'}
    />
  )
}

function InstructorForm({ roadmapId, ideas, initialName, initialTone }: {
  roadmapId: string
  ideas: Suggestion[] | null
  initialName: string
  initialTone: Tone
}) {
  const api = useApi()
  const qc = useQueryClient()
  const suggested = (ideas ?? []).some((s) => s.name === initialName)
  const [picked, setPicked] = useState(suggested ? initialName : '')
  const [typed, setTyped] = useState(suggested ? '' : initialName)
  const [tone, setTone] = useState<Tone>(initialTone)
  const [busy, setBusy] = useState(false)
  const [savedNow, setSavedNow] = useState(false)
  const [errors, setErrors] = useState<string[]>([])
  const name = (typed.trim() || picked).trim()

  const save = async () => {
    setBusy(true)
    setErrors([])
    try {
      const { data } = await api.PUT('/roadmaps/{id}/instructor', {
        params: { path: { id: roadmapId } },
        body: { name, tone },
      })
      if (data) {
        qc.setQueryData(['instructor', roadmapId], data)
        setSavedNow(true)
      } else setErrors(['That name didn’t work. Use 1 to 60 characters.'])
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="setup">
      <RoadmapHeader roadmapId={roadmapId} />
      <h1>Meet your instructor</h1>
      <p className="setup__hint">Your instructor coaches you through this roadmap and signs every message.</p>

      <fieldset className="setup__group">
        <legend>Name</legend>
        {ideas ? (
          ideas.map((s) => (
            <label key={s.name} className="radio name-card">
              <input type="radio" name="instructor-name" value={s.name} checked={!typed.trim() && picked === s.name}
                onChange={() => { setPicked(s.name); setTyped(''); setSavedNow(false) }} />
              <span>{s.name}<small>{s.reason}</small></span>
            </label>
          ))
        ) : (
          <p className="setup__hint">No name ideas right now. Type a name you like.</p>
        )}
        <label className="field">
          {ideas ? 'Or type your own' : 'Type a name'}
          <input value={typed} maxLength={60} onChange={(e) => { setTyped(e.target.value); setSavedNow(false) }} />
        </label>
      </fieldset>

      <fieldset className="setup__group">
        <legend>Tone</legend>
        {TONES.map((t) => (
          <label key={t.value} className="radio name-card">
            <input type="radio" name="tone" value={t.value} checked={tone === t.value}
              onChange={() => { setTone(t.value); setSavedNow(false) }} />
            <span>{t.label}<small>“{t.sample}”</small></span>
          </label>
        ))}
      </fieldset>

      {errors.length > 0 && <div className="card" role="alert">{errors.map((e) => <p key={e}>{e}</p>)}</div>}
      <button type="button" className="primary" disabled={busy || !name} onClick={save}>Save my instructor</button>
      {savedNow && (
        <>
          <p role="status" className="setup__hint">Saved.</p>
          <p><Link to={`/setup/review/${roadmapId}`} className="primary">Next: review your plan</Link></p>
        </>
      )}
      <p><Link to={`/setup/estimate/${roadmapId}`}>Back to your finish date</Link></p>
    </main>
  )
}

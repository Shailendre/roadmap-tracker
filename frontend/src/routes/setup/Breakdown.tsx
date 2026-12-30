import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useApi } from '../../api/ApiProvider'
import type { components } from '../../api/schema'
import { StructureEditor } from '../../components/MissionEditor'
import { blankStation, totalMinutes, type StationDraft } from '../../lib/structure'
import './setup.css'

type Structure = components['schemas']['Structure']
type Notes = { warnings: string[]; unsized: string[] }

const STEP_TEXT: Record<string, string> = {
  reading: 'Reading your roadmap…',
  repairing: 'Fixing a few details…',
  saving: 'Saving your missions…',
}
const usd = (n: number) => '$' + n.toFixed(2)
const BY_HAND = 'Add your stations and missions by hand. Everything after this step works the same.'

/** Only the fields the server takes; read-only ones (position, state, basis) stay behind. */
function toRequest(stations: StationDraft[], version: number) {
  return {
    structure_version: version,
    stations: stations.map((s) => ({
      id: s.id ?? null, title: s.title, project_title: s.project_title, project_description: s.project_description,
      missions: s.missions.map((m) => ({
        id: m.id ?? null, title: m.title, est_minutes: Number(m.est_minutes), ten_min_version: m.ten_min_version,
        full_version: m.full_version, finish_criteria: m.finish_criteria, optional: m.optional,
      })),
    })),
  }
}

function fromServer(s: Structure): StationDraft[] {
  return (s.stations ?? []).map((st) => ({
    id: st.id, title: st.title, project_title: st.project_title, project_description: st.project_description ?? '',
    missions: st.missions.map((m) => ({
      id: m.id, title: m.title, full_version: m.full_version, ten_min_version: m.ten_min_version,
      finish_criteria: m.finish_criteria, est_minutes: m.est_minutes, optional: m.optional ?? false,
      duration_basis: m.duration_basis,
    })),
  }))
}

/** Wizard step 3 (US3): the AI breaks the pasted text into stations and missions, or the learner enters them. */
export function Breakdown({ roadmapId, pollMs = 1500 }: { roadmapId: string; pollMs?: number }) {
  const api = useApi()
  const queryClient = useQueryClient()
  const path = { params: { path: { id: roadmapId } } }
  const structure = useQuery({
    queryKey: ['structure', roadmapId],
    queryFn: async () => (await api.GET('/roadmaps/{id}/structure', path)).data,
  })
  const [jobId, setJobId] = useState<string | null>(null)
  const [manual, setManual] = useState<string | null>(null) // why we're entering by hand, if we are
  const [notes, setNotes] = useState<Notes | null>(null)
  const [justSaved, setJustSaved] = useState(false) // survives the form reloading the saved version
  const job = useQuery({
    queryKey: ['job', jobId],
    enabled: jobId !== null,
    queryFn: async () => (await api.GET('/jobs/{id}', { params: { path: { id: jobId! } } })).data,
    refetchInterval: (q) => {
      const s = q.state.data?.status
      return s === 'queued' || s === 'running' || s === 'estimating' ? pollMs : false
    },
  })

  // A finished job hands over to the editor (adjusting state while rendering, not in an effect).
  const status = job.data?.status
  if (jobId && status === 'succeeded') {
    const r = (job.data?.result ?? {}) as { warnings?: string[]; unsized_items?: string[] }
    setNotes({ warnings: r.warnings ?? [], unsized: r.unsized_items ?? [] })
    setJobId(null)
    void queryClient.invalidateQueries({ queryKey: ['structure', roadmapId] })
  } else if (jobId && status === 'failed') {
    setJobId(null)
    setManual('The AI couldn\u2019t finish this one. Try again, or add your stations and missions by hand.')
  }

  async function startAi() {
    setManual(null)
    setNotes(null)
    const { data, response } = await api.POST('/roadmaps/{id}/breakdown', path)
    if (data?.id) setJobId(data.id)
    else if (response.status === 402 || response.status === 503) setManual(BY_HAND)
  }

  async function confirm(id: string) {
    await api.POST('/jobs/{id}/confirm', { params: { path: { id } } })
    await job.refetch()
  }

  if (structure.isPending) return <p aria-busy="true">Loading…</p>
  const saved = structure.data ?? { stations: [], structure_version: 0 }
  const hasStructure = (saved.stations ?? []).length > 0
  const waiting = jobId !== null && status === 'awaiting_confirm'
  const running = jobId !== null && !waiting

  return (
    <section className="setup">
      <h1>Break it into missions</h1>
      <p className="setup__hint">
        Each mission fits one session, with a 10-minute version for busy days. Each station ends with something you can show.
      </p>

      {running && (
        <p aria-live="polite" aria-busy="true">{STEP_TEXT[job.data?.progress?.current ?? ''] ?? 'Starting…'}</p>
      )}
      {waiting && jobId && (
        <div className="card">
          <p>This breakdown will cost about {usd(job.data?.est_cost_usd ?? 0)} of this roadmap&rsquo;s AI budget. Go ahead?</p>
          <div className="row">
            <button type="button" className="primary" onClick={() => confirm(jobId)}>Go ahead</button>
            <button type="button" className="secondary" onClick={() => { setJobId(null); setManual(BY_HAND) }}>
              Enter it by hand
            </button>
          </div>
        </div>
      )}

      {!hasStructure && manual === null && !jobId && (
        <div className="row">
          <button type="button" className="primary" onClick={startAi}>Break it down with AI</button>
          <button type="button" className="secondary" onClick={() => setManual('')}>Enter it by hand</button>
        </div>
      )}
      {manual && <p className="warn">{manual}</p>}
      {notes && (notes.warnings.length > 0 || notes.unsized.length > 0) && (
        <div className="card">
          {notes.warnings.length > 0 && (
            <><h2>Worth a look</h2><ul>{notes.warnings.map((w) => <li key={w}>{w}</li>)}</ul></>
          )}
          {notes.unsized.length > 0 && (
            <><h2>Couldn&rsquo;t size these</h2><ul>{notes.unsized.map((u) => <li key={u}>{u}</li>)}</ul></>
          )}
        </div>
      )}

      {(hasStructure || manual !== null) && !jobId && (
        <StructureForm
          key={saved.structure_version}
          roadmapId={roadmapId}
          version={saved.structure_version ?? 0}
          initial={hasStructure ? fromServer(saved) : [blankStation()]}
          canRedoWithAi={hasStructure}
          onRedo={startAi}
          justSaved={justSaved}
          onSavedChange={setJustSaved}
        />
      )}
    </section>
  )
}

function StructureForm({ roadmapId, version, initial, canRedoWithAi, onRedo, justSaved, onSavedChange }: {
  roadmapId: string
  version: number
  initial: StationDraft[]
  canRedoWithAi: boolean
  onRedo: () => void
  justSaved: boolean
  onSavedChange: (saved: boolean) => void
}) {
  const api = useApi()
  const queryClient = useQueryClient()
  const [stations, setStations] = useState(initial)
  const [errors, setErrors] = useState<string[]>([])
  const [saving, setSaving] = useState(false)
  const missions = stations.reduce((n, s) => n + s.missions.length, 0)
  const hours = Math.round(totalMinutes(stations) / 6) / 10

  async function save() {
    setSaving(true)
    setErrors([])
    try {
      const { data, error } = await api.PUT('/roadmaps/{id}/structure', {
        params: { path: { id: roadmapId } },
        body: toRequest(stations, version),
      })
      if (data) {
        onSavedChange(true)
        queryClient.setQueryData(['structure', roadmapId], data)
      } else {
        setErrors((error as { errors?: string[] } | undefined)?.errors ?? [])
      }
    } finally {
      setSaving(false)
    }
  }

  function redo() {
    if (window.confirm('Replace these stations and missions with a new AI breakdown?')) onRedo()
  }

  return (
    <>
      <p className="setup__hint">
        {stations.length} station{stations.length === 1 ? '' : 's'}, {missions} mission{missions === 1 ? '' : 's'},
        about {hours} hours of learning (estimated).
      </p>
      <StructureEditor stations={stations} onChange={(next) => { setStations(next); onSavedChange(false) }} />
      {errors.length > 0 && (
        <div className="card" role="alert">
          <h2>A few things to fix</h2>
          <ul>{errors.map((e) => <li key={e}>{e}</li>)}</ul>
        </div>
      )}
      {justSaved && <p role="status" className="setup__hint">Saved.</p>}
      <div className="row">
        <button type="button" className="primary" disabled={saving} onClick={save}>Save missions</button>
        {canRedoWithAi && <button type="button" className="link" onClick={redo}>Redo with AI</button>}
      </div>
      {(canRedoWithAi || justSaved) && (
        <Link to={`/setup/policy/${roadmapId}`} className="secondary">Next: your plan rules</Link>
      )}
    </>
  )
}

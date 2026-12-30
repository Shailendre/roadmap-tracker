import { keepPreviousData, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useApi } from '../../api/ApiProvider'
import type { components } from '../../api/schema'
import { EstimatePanel, type Fix } from '../../components/EstimatePanel'
import { formatDate } from '../../lib/dates'
import { fromServer, toRequest } from '../../lib/structure'
import './setup.css'

type Plan = components['schemas']['Plan']
type Targets = { working_target_min: number; free_target_min: number }
type Problem = { reasons?: string[]; errors?: string[] } | undefined

const DEBOUNCE_MS = 400
const inRange = (n: number) => Number.isInteger(n) && n >= 10 && n <= 240

function useDebounced<T>(value: T, ms: number): T {
  const [settled, setSettled] = useState(value)
  useEffect(() => {
    const t = setTimeout(() => setSettled(value), ms)
    return () => clearTimeout(t)
  }, [value, ms])
  return settled
}

/** Wizard step 5 (US5): a rough but honest finish date, then Accept. */
export function Estimate({ roadmapId }: { roadmapId: string }) {
  const api = useApi()
  const policy = useQuery({
    queryKey: ['policy', roadmapId],
    queryFn: async () => (await api.GET('/roadmaps/{id}/policy', { params: { path: { id: roadmapId } } })).data,
  })
  if (policy.isPending || !policy.data) return <p aria-busy="true">Working out your finish date…</p>
  const saved = {
    working_target_min: policy.data.working_target_min ?? 30,
    free_target_min: policy.data.free_target_min ?? 60,
  }
  return <EstimateStep roadmapId={roadmapId} saved={saved} />
}

function EstimateStep({ roadmapId, saved }: { roadmapId: string; saved: Targets }) {
  const api = useApi()
  const qc = useQueryClient()
  const path = { params: { path: { id: roadmapId } } }
  const [working, setWorking] = useState(String(saved.working_target_min))
  const [free, setFree] = useState(String(saved.free_target_min))
  const [busy, setBusy] = useState(false)
  const [problems, setProblems] = useState<string[]>([])
  const [plan, setPlan] = useState<Plan | null>(null)

  const asked = useDebounced({ working: Number(working), free: Number(free) }, DEBOUNCE_MS)
  const valid = inRange(asked.working) && inRange(asked.free)
  const whatIf: Partial<Targets> = {}
  if (asked.working !== saved.working_target_min) whatIf.working_target_min = asked.working
  if (asked.free !== saved.free_target_min) whatIf.free_target_min = asked.free
  const changed = Number(working) !== saved.working_target_min || Number(free) !== saved.free_target_min

  const estimate = useQuery({
    queryKey: ['estimate', roadmapId, asked.working, asked.free],
    enabled: valid,
    placeholderData: keepPreviousData,
    queryFn: async () => {
      const { data, error } = await api.POST('/roadmaps/{id}/estimate', {
        ...path,
        body: Object.keys(whatIf).length ? whatIf : undefined,
      })
      if (error) {
        const p = error as Problem
        return { problems: p?.reasons ?? p?.errors ?? ['The estimate could not be made.'] }
      }
      return { estimate: data! }
    },
  })

  const refresh = async () => {
    await qc.invalidateQueries({ queryKey: ['estimate', roadmapId] })
  }

  const savePolicy = async (changes: Partial<Targets>) => {
    const { data } = await api.PUT('/roadmaps/{id}/policy', { ...path, body: changes })
    if (data) {
      qc.setQueryData(['policy', roadmapId], data)
      if (changes.working_target_min) setWorking(String(changes.working_target_min))
      if (changes.free_target_min) setFree(String(changes.free_target_min))
    }
  }

  const markOptional = async (ids: string[]) => {
    const { data } = await api.GET('/roadmaps/{id}/structure', path)
    if (!data) return
    const stations = fromServer(data).map((s) => ({
      ...s,
      missions: s.missions.map((m) => (m.id && ids.includes(m.id) ? { ...m, optional: true } : m)),
    }))
    const put = await api.PUT('/roadmaps/{id}/structure', { ...path, body: toRequest(stations, data.structure_version ?? 0) })
    if (put.data) qc.setQueryData(['structure', roadmapId], put.data)
  }

  const applyFix = async (fix: Fix) => {
    setBusy(true)
    try {
      if (fix.patch.policy) await savePolicy(fix.patch.policy)
      else if (fix.patch.optional_mission_ids) await markOptional(fix.patch.optional_mission_ids)
      else if (fix.patch.target_date) {
        await api.PATCH('/roadmaps/{id}', { ...path, body: { target_date: fix.patch.target_date } })
        await qc.invalidateQueries({ queryKey: ['roadmap', roadmapId] })
      }
      await refresh()
    } finally {
      setBusy(false)
    }
  }

  const keepTargets = async () => {
    setBusy(true)
    try {
      await savePolicy({ working_target_min: Number(working), free_target_min: Number(free) })
      await refresh()
    } finally {
      setBusy(false)
    }
  }

  const accept = async () => {
    setBusy(true)
    setProblems([])
    try {
      const { data, error } = await api.POST('/roadmaps/{id}/accept', path)
      if (data) {
        setPlan(data)
        await qc.invalidateQueries({ queryKey: ['roadmaps'] })
      } else setProblems((error as Problem)?.reasons ?? ['The plan could not be accepted.'])
    } finally {
      setBusy(false)
    }
  }

  const result = estimate.data
  return (
    <main className="setup">
      <h1>Your finish date</h1>
      <p className="setup__hint">Step 5 of 5. Try other daily targets and watch the date move. Nothing is saved until you keep it.</p>

      <section className="setup__group" aria-label="Try other targets">
        <div className="row">
          <label className="field">
            Minutes on a working day
            <input type="number" min={10} max={240} value={working} onChange={(e) => setWorking(e.target.value)} />
          </label>
          <label className="field">
            Minutes on a free day
            <input type="number" min={10} max={240} value={free} onChange={(e) => setFree(e.target.value)} />
          </label>
        </div>
        {!(inRange(Number(working)) && inRange(Number(free))) && (
          <p className="setup__hint">Targets are between 10 and 240 minutes.</p>
        )}
        {changed && (
          <button type="button" className="secondary" disabled={busy || !valid} onClick={keepTargets}>
            Keep these targets
          </button>
        )}
      </section>

      {estimate.isPending && valid && <p aria-busy="true">Working out your finish date…</p>}
      {result?.problems && (
        <div className="card" role="alert">
          <p>The plan can't be made yet:</p>
          <ul>{result.problems.map((p) => <li key={p}>{p}</li>)}</ul>
        </div>
      )}
      {result?.estimate && <EstimatePanel estimate={result.estimate} onFix={applyFix} busy={busy} />}

      {problems.length > 0 && (
        <div className="card" role="alert">
          <p>Before you accept:</p>
          <ul>{problems.map((p) => <li key={p}>{p}</li>)}</ul>
        </div>
      )}
      {plan ? (
        <>
          <p role="status">
            Plan accepted. First session: {formatDate(plan.first_session.date)}. {plan.first_session.intention}.
          </p>
          <Link to="/" className="primary">Go to Today</Link>
        </>
      ) : (
        result?.estimate && (
          <button type="button" className="primary" disabled={busy || changed} onClick={accept}>
            Accept this plan
          </button>
        )
      )}
      {changed && !plan && <p className="setup__hint">Keep or undo the new targets before accepting.</p>}
      <p><Link to={`/setup/policy/${roadmapId}`}>Back to your plan rules</Link></p>
    </main>
  )
}

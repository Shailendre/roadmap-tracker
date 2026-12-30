import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useApi } from '../../api/ApiProvider'
import type { components } from '../../api/schema'
import { BasisBadge } from '../../components/BasisBadge'
import { RoadmapHeader } from '../../components/RoadmapHeader'
import { formatDate, formatMinutes } from '../../lib/dates'
import './setup.css'

type Plan = components['schemas']['Plan']
type Problem = { reasons?: string[] } | undefined

/** The last step: everything at a glance, then Accept (design §4.1, §4.9; US5-4, US6). */
export function Review({ roadmapId }: { roadmapId: string }) {
  const api = useApi()
  const qc = useQueryClient()
  const path = { params: { path: { id: roadmapId } } }
  const roadmap = useQuery({ queryKey: ['roadmap', roadmapId], queryFn: async () => (await api.GET('/roadmaps/{id}', path)).data })
  const instructor = useQuery({ queryKey: ['instructor', roadmapId], queryFn: async () => (await api.GET('/roadmaps/{id}/instructor', path)).data })
  const policy = useQuery({ queryKey: ['policy', roadmapId], queryFn: async () => (await api.GET('/roadmaps/{id}/policy', path)).data })
  const estimate = useQuery({
    queryKey: ['estimate', roadmapId, 'saved'],
    queryFn: async () => (await api.POST('/roadmaps/{id}/estimate', path)).data ?? null,
  })
  const [busy, setBusy] = useState(false)
  const [problems, setProblems] = useState<string[]>([])
  const [plan, setPlan] = useState<Plan | null>(null)

  if (!roadmap.data || instructor.isPending) return <p aria-busy="true">Putting your plan together…</p>
  const rm = roadmap.data
  const name = instructor.data?.name
  const e = estimate.data

  const accept = async () => {
    setBusy(true)
    setProblems([])
    try {
      const { data, error } = await api.POST('/roadmaps/{id}/accept', path)
      if (data) {
        setPlan(data)
        await Promise.all([
          qc.invalidateQueries({ queryKey: ['roadmaps'] }),
          qc.invalidateQueries({ queryKey: ['roadmap', roadmapId] }),
        ])
      } else setProblems((error as Problem)?.reasons ?? ['The plan could not be accepted.'])
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="setup">
      <RoadmapHeader roadmapId={roadmapId} />
      <h1>Review your plan</h1>
      <dl className="setup__group review">
        <dt>Goal</dt>
        <dd>{rm.goal}</dd>
        {rm.why && (<><dt>Why</dt><dd>{rm.why}</dd></>)}
        <dt>Finish</dt>
        <dd>
          {e ? (
            <>
              {formatDate(e.finish_date, { year: true })} <BasisBadge basis={e.basis} />
              <br />
              <span className="setup__hint">About {formatMinutes(e.weekly_load_min)} a week, starting {formatDate(e.start_date)}</span>
            </>
          ) : (
            <Link to={`/setup/estimate/${roadmapId}`}>See your finish date</Link>
          )}
        </dd>
        <dt>Instructor</dt>
        <dd>
          {name ? `${name}, ${instructor.data?.tone}` : <Link to={`/setup/instructor/${roadmapId}`}>Choose your instructor</Link>}
        </dd>
        <dt>Streak rule</dt>
        <dd>{policy.data?.streak_rule_sentence}</dd>
      </dl>

      {problems.length > 0 && (
        <div className="card" role="alert">
          <p>Before you accept:</p>
          <ul>{problems.map((p) => <li key={p}>{p}</li>)}</ul>
        </div>
      )}
      {plan ? (
        <>
          <p role="status">
            Plan accepted. First session: {formatDate(plan.first_session.date)}{name ? ` with ${name}` : ''}.{' '}
            {plan.first_session.intention}.
          </p>
          <Link to="/" className="primary">Go to Today</Link>
        </>
      ) : (
        rm.state === 'draft' && (
          <button type="button" className="primary" disabled={busy} onClick={accept}>Accept this plan</button>
        )
      )}
      <p><Link to={`/setup/instructor/${roadmapId}`}>Back to your instructor</Link></p>
    </main>
  )
}

import { useQuery } from '@tanstack/react-query'
import { Navigate, useLocation, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { useApi } from '../../api/ApiProvider'
import { Roadmap } from './Roadmap'

/** /setup/roadmap: resume the newest draft rather than start a duplicate (`?new` starts one).
 *  /setup/roadmap/:id: edit that roadmap. */
export function RoadmapStep() {
  const api = useApi()
  const navigate = useNavigate()
  const { id } = useParams()
  const [search] = useSearchParams()
  const location = useLocation()
  const fresh = search.has('new')
  const list = useQuery({
    queryKey: ['roadmaps'],
    enabled: !id && !fresh,
    queryFn: async () => (await api.GET('/roadmaps')).data ?? [],
  })

  if (!id && !fresh) {
    if (list.isPending) return <p aria-busy="true">Loading…</p>
    const draft = list.data?.find((r) => r.state === 'draft')
    if (draft) return <Navigate to={`/setup/roadmap/${draft.id}`} replace />
  }
  const savedNow = (location.state as { saved?: boolean } | null)?.saved
  return (
    <>
      {savedNow && <p role="status" className="setup__hint">Saved. You can edit this any time.</p>}
      <Roadmap
        key={id ?? 'new'}
        roadmapId={id}
        onSaved={(savedId) => navigate(`/setup/roadmap/${savedId}`, { replace: true, state: { saved: true } })}
      />
    </>
  )
}

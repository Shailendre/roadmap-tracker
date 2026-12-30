import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, Navigate, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { useApi } from '../../api/ApiProvider'
import { Roadmap } from './Roadmap'

/** /setup/roadmap: resume the newest draft rather than start a duplicate (`?new` starts one).
 *  /setup/roadmap/:id: edit that roadmap. Saving goes on to step 3, the missions. */
export function RoadmapStep() {
  const api = useApi()
  const navigate = useNavigate()
  const { id } = useParams()
  const [search] = useSearchParams()
  const fresh = search.has('new')
  const list = useQuery({
    queryKey: ['roadmaps'],
    enabled: !id && !fresh,
    queryFn: async () => (await api.GET('/roadmaps')).data ?? [],
  })

  // Once saved we are leaving for step 3: the list refresh must not redirect back to the draft
  // (navigation runs in a transition, so this page stays mounted a moment; found by the e2e).
  const [leaving, setLeaving] = useState(false)
  if (!id && !fresh && !leaving) {
    if (list.isPending) return <p aria-busy="true">Loading…</p>
    const draft = list.data?.find((r) => r.state === 'draft')
    if (draft) return <Navigate to={`/setup/roadmap/${draft.id}`} replace />
  }
  return (
    <>
      {id && (
        <p className="setup__hint">
          Already saved? <Link to={`/setup/breakdown/${id}`}>Go to your missions</Link>
        </p>
      )}
      <Roadmap
        key={id ?? 'new'}
        roadmapId={id}
        // Go on to step 3. Back still reopens the draft, since /setup/roadmap redirects to it.
        onSaved={(savedId) => {
          setLeaving(true)
          navigate(`/setup/breakdown/${savedId}`)
        }}
      />
    </>
  )
}

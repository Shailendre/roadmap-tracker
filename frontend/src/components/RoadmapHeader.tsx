import { useQuery } from '@tanstack/react-query'
import { useApi } from '../api/ApiProvider'
import './components.css'

/** The instructor's name on every roadmap page (US6-4, IN-2), with the goal it coaches. */
export function RoadmapHeader({ roadmapId }: { roadmapId: string }) {
  const api = useApi()
  const path = { params: { path: { id: roadmapId } } }
  const roadmap = useQuery({
    queryKey: ['roadmap', roadmapId],
    queryFn: async () => (await api.GET('/roadmaps/{id}', path)).data,
  })
  const instructor = useQuery({
    queryKey: ['instructor', roadmapId],
    queryFn: async () => (await api.GET('/roadmaps/{id}/instructor', path)).data,
  })
  if (!roadmap.data) return null
  const name = instructor.data?.name
  return (
    <header className="roadmap-header" aria-label="This roadmap">
      {name && <strong className="roadmap-header__instructor">{name}</strong>}
      <span className="roadmap-header__goal">{roadmap.data.goal}</span>
    </header>
  )
}

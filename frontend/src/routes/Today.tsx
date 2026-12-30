import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { useApi } from '../api/ApiProvider'

/** Today. The daily loop arrives in unit 001; until the week is set up, point there. */
export function Today() {
  const api = useApi()
  const week = useQuery({ queryKey: ['availability'], queryFn: async () => (await api.GET('/availability')).data })
  return (
    <section>
      <h1>Today</h1>
      {week.data?.version === 0 ? (
        <p>
          First, tell me roughly what your week looks like. <Link to="/setup">Set up your week</Link>
        </p>
      ) : (
        <p>Your daily sessions will show here.</p>
      )}
    </section>
  )
}

import { useQuery } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { useApi } from '../api/ApiProvider'

/** Loads the profile right after sign-in. A 403 (not the allowed account, D1) signs the
 * user out through the API client before any screen is shown. */
export function MeGate({ children }: { children: ReactNode }) {
  const api = useApi()
  const me = useQuery({ queryKey: ['me'], queryFn: async () => (await api.GET('/me')).data ?? null })
  if (me.isPending) return <p aria-busy="true" className="visually-hidden">Loading…</p>
  return <>{children}</>
}

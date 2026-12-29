import type { ReactNode } from 'react'
import { useAuth } from './AuthProvider'
import { LoginPage } from './LoginPage'

/** Everything inside needs a signed-in learner; otherwise the magic-link form is shown. */
export function RequireAuth({ children }: { children: ReactNode }) {
  const { status } = useAuth()
  if (status === 'loading') return <p aria-busy="true" className="visually-hidden">Loading…</p>
  if (status === 'signedOut') return <LoginPage />
  return <>{children}</>
}

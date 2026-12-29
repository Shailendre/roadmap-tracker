import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import type { AuthClient, Session } from './types'

type Status = 'loading' | 'signedOut' | 'signedIn'

type AuthValue = {
  status: Status
  session: Session | null
  /** Always the latest token, safe to call from outside React (the API client). */
  getToken: () => string | null
  sendMagicLink: (email: string) => Promise<void>
  signOut: () => Promise<void>
}

const AuthContext = createContext<AuthValue | null>(null)

export function AuthProvider({ client, children }: { client: AuthClient; children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null)
  const [loaded, setLoaded] = useState(false)
  const tokenRef = useRef<string | null>(null)

  useEffect(() => {
    let live = true
    const apply = (s: Session | null) => {
      tokenRef.current = s?.accessToken ?? null
      setSession(s)
      setLoaded(true)
    }
    const unsubscribe = client.onChange((s) => live && apply(s))
    void client.getSession().then((s) => live && apply(s))
    return () => {
      live = false
      unsubscribe()
    }
  }, [client])

  const getToken = useCallback(() => tokenRef.current, [])
  const value = useMemo<AuthValue>(
    () => ({
      status: !loaded ? 'loading' : session ? 'signedIn' : 'signedOut',
      session,
      getToken,
      sendMagicLink: (email) => client.sendMagicLink(email),
      signOut: () => client.signOut(),
    }),
    [client, getToken, loaded, session],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthValue {
  const value = useContext(AuthContext)
  if (!value) throw new Error('useAuth must be used inside <AuthProvider>')
  return value
}

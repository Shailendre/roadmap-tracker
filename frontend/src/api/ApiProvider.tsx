import { createContext, useContext, useMemo, type ReactNode } from 'react'
import { useAuth } from '../auth/AuthProvider'
import { useToast } from '../ui/Toaster'
import { createApi, type Api } from './client'

export const ApiContext = createContext<Api | null>(null)

export function ApiProvider({
  children,
  fetch,
}: {
  children: ReactNode
  fetch?: (req: Request) => Promise<Response>
}) {
  const { getToken, signOut } = useAuth()
  const toast = useToast()
  const api = useMemo(
    () =>
      createApi({
        getToken,
        onUnauthorized: () => void signOut(),
        onForbidden: () => {
          toast.error('This app is private, and this account is not on its list.')
          void signOut()
        },
        onError: (message) => toast.error(message),
        fetch,
      }),
    [getToken, signOut, toast, fetch],
  )
  return <ApiContext.Provider value={api}>{children}</ApiContext.Provider>
}

export function useApi(): Api {
  const api = useContext(ApiContext)
  if (!api) throw new Error('useApi must be used inside <ApiProvider>')
  return api
}

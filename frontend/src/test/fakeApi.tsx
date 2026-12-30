import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render } from '@testing-library/react'
import type { ReactNode } from 'react'
import { MemoryRouter } from 'react-router-dom'
import { ApiContext } from '../api/ApiProvider'
import { createApi } from '../api/client'
import { ToastProvider } from '../ui/Toaster'

/** Return a value for a 2xx JSON reply, or a Response (e.g. `problem(503, …)`) for anything else. */
type Handler = (body: unknown) => unknown
export type Call = { method: string; path: string; body: unknown }

/** A fake backend behind the real typed client: routes are "METHOD /path" → handler. */
export function fakeBackend(routes: Record<string, Handler>) {
  const calls: Call[] = []
  const fetch = async (req: Request) => {
    const path = new URL(req.url).pathname.replace(/^\/api/, '')
    const text = req.method === 'GET' ? '' : await req.text()
    const body = text ? JSON.parse(text) : undefined
    calls.push({ method: req.method, path, body })
    const key = Object.keys(routes).find((k) => {
      const [m, p] = k.split(' ')
      return m === req.method && new RegExp(`^${p.replace(/\{[^}]+\}/g, '[^/]+')}$`).test(path)
    })
    if (!key) return new Response(null, { status: 404 })
    const out = routes[key](body)
    if (out instanceof Response) return out
    const status = req.method === 'POST' && path !== '/availability/suggest-slots' ? 201 : 200
    return Response.json(out, { status })
  }
  const api = createApi({
    baseUrl: 'http://test/api',
    fetch,
    getToken: () => 't',
    onUnauthorized: () => {},
    onForbidden: () => {},
    onError: () => {},
  })
  const calledWith = (method: string, path: string) =>
    calls.filter((c) => c.method === method && c.path === path)
  return { api, calls, calledWith }
}

export const problem = (status: number, extra: Record<string, unknown> = {}) =>
  Response.json({ status, title: 'Problem', ...extra }, { status, headers: { 'content-type': 'application/problem+json' } })

export function renderWithApi(ui: ReactNode, api: ReturnType<typeof fakeBackend>['api']) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <ToastProvider>
      <ApiContext.Provider value={api}>
        <QueryClientProvider client={qc}>
          <MemoryRouter>{ui}</MemoryRouter>
        </QueryClientProvider>
      </ApiContext.Provider>
    </ToastProvider>,
  )
}

import createClient, { type Middleware } from 'openapi-fetch'
import type { paths } from './schema'

export type ApiDeps = {
  getToken: () => string | null
  /** 401: the session expired or is invalid; sign in again. */
  onUnauthorized: () => void
  /** 403: signed in, but not the allowed account (D1). */
  onForbidden: () => void
  /** Anything else worth telling the learner, in plain words. */
  onError: (message: string) => void
  baseUrl?: string
  fetch?: (req: Request) => Promise<Response>
}

type Problem = { title?: string; detail?: string; fallback?: string; reasons?: string[]; errors?: string[] }

/** A screen shows these itself (a manual path, what's missing, field errors): no toast as well. */
const handledOnScreen = (p: Problem) => Boolean(p.fallback || p.reasons?.length || p.errors?.length)

/** Typed client for the backend, generated from contracts/openapi.yaml (`npm run gen:api`). */
export function createApi(deps: ApiDeps) {
  const client = createClient<paths>({
    baseUrl: deps.baseUrl ?? `${window.location.origin}/api`,
    fetch: deps.fetch,
  })
  const middleware: Middleware = {
    onRequest({ request }) {
      const token = deps.getToken()
      if (token) request.headers.set('Authorization', `Bearer ${token}`)
      return request
    },
    async onResponse({ response }) {
      if (response.ok) return response
      if (response.status === 401) deps.onUnauthorized()
      else if (response.status === 403) deps.onForbidden()
      else {
        const problem: Problem = await response
          .clone()
          .json()
          .catch(() => ({}))
        if (!handledOnScreen(problem)) {
          deps.onError(problem.detail ?? problem.title ?? 'Something went wrong. Please try again.')
        }
      }
      return response
    },
    onError() {
      deps.onError('No connection to the server. Check your connection and try again.')
    },
  }
  client.use(middleware)
  return client
}

export type Api = ReturnType<typeof createApi>

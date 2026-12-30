import { describe, expect, it, vi } from 'vitest'
import { createApi } from './client'

const JOB = '6f1c2a8e-3c55-4c6e-9d9e-1f0f6f4e2b11'

function deps(response: Response | Error) {
  const fetch = vi.fn(async (req: Request) => {
    if (response instanceof Error) throw response
    void req
    return response.clone()
  })
  return {
    fetch,
    getToken: () => 'jwt-1',
    onUnauthorized: vi.fn(),
    onForbidden: vi.fn(),
    onError: vi.fn(),
  }
}

const problem = (status: number, body: object) =>
  new Response(JSON.stringify({ status, ...body }), {
    status,
    headers: { 'content-type': 'application/problem+json' },
  })

describe('API client (T027, R6)', () => {
  it('calls /api with the bearer token and returns typed data', async () => {
    const d = deps(Response.json({ id: JOB, status: 'running' }))
    const api = createApi({ ...d, baseUrl: 'http://test/api' })
    const { data } = await api.GET('/jobs/{id}', { params: { path: { id: JOB } } })
    expect(data?.status).toBe('running')
    const req = d.fetch.mock.calls[0][0] as Request
    expect(req.url).toBe(`http://test/api/jobs/${JOB}`)
    expect(req.headers.get('authorization')).toBe('Bearer jwt-1')
  })

  it('401 asks for sign-in again, without an error toast', async () => {
    const d = deps(problem(401, { title: 'Unauthorized' }))
    await createApi({ ...d, baseUrl: 'http://test/api' }).GET('/me')
    expect(d.onUnauthorized).toHaveBeenCalledOnce()
    expect(d.onError).not.toHaveBeenCalled()
  })

  it('403 means another account: the private-app path', async () => {
    const d = deps(problem(403, { title: 'Forbidden', detail: 'This app is private' }))
    await createApi({ ...d, baseUrl: 'http://test/api' }).GET('/me')
    expect(d.onForbidden).toHaveBeenCalledOnce()
  })

  it('no toast for problems the screen shows itself: AI fallback, reasons, field errors', async () => {
    for (const extra of [{ fallback: 'type_name' }, { reasons: ['Confirm a slot'] }, { errors: ['too long'] }]) {
      const d = deps(problem(503, { title: 'Unavailable', detail: 'No AI', ...extra }))
      await createApi({ ...d, baseUrl: 'http://test/api' }).GET('/me')
      expect(d.onError).not.toHaveBeenCalled()
    }
  })

  it('other errors show the problem detail, else the title', async () => {
    const d1 = deps(problem(409, { title: 'Conflict', detail: 'Not waiting for confirmation' }))
    await createApi({ ...d1, baseUrl: 'http://test/api' }).GET('/me')
    expect(d1.onError).toHaveBeenCalledWith('Not waiting for confirmation')

    const d2 = deps(problem(500, { title: 'Internal Server Error' }))
    await createApi({ ...d2, baseUrl: 'http://test/api' }).GET('/me')
    expect(d2.onError).toHaveBeenCalledWith('Internal Server Error')
  })

  it('a network failure shows an offline message', async () => {
    const d = deps(new TypeError('Failed to fetch'))
    await expect(createApi({ ...d, baseUrl: 'http://test/api' }).GET('/me')).rejects.toThrow()
    expect(d.onError).toHaveBeenCalledWith(expect.stringMatching(/connection/i))
  })
})

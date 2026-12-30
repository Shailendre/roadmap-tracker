import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import App from './App'
import type { AuthClient } from './auth/types'

const signedIn: AuthClient = {
  getSession: async () => ({ accessToken: 't', email: 'me@example.com' }),
  onChange: () => () => {},
  sendMagicLink: async () => {},
  signOut: async () => {},
}

describe('App wiring (T027, T037)', () => {
  it('a signed-in learner sees the shell and can reach Settings', async () => {
    const fetch = async (req: Request) => {
      const path = new URL(req.url, 'http://test').pathname
      if (path === '/api/me') return Response.json({ tz: 'UTC', learner_type: null })
      if (path === '/api/availability') return Response.json({ version: 0 })
      return new Response(null, { status: 404 })
    }
    render(<App authClient={signedIn} fetch={fetch} />)
    expect(await screen.findByRole('banner')).toHaveTextContent('Learning Tracker')
    await userEvent.click(screen.getByRole('link', { name: 'Settings' }))
    expect(await screen.findByText('Signed in as me@example.com')).toBeVisible()
  })
})

it('a new learner is pointed to week setup from Today', async () => {
  window.history.pushState({}, '', '/')
  const fetch = async (req: Request) => {
    const path = new URL(req.url, 'http://test').pathname
    if (path === '/api/me') return Response.json({ tz: 'UTC', learner_type: null })
    return Response.json({ version: 0 })
  }
  render(<App authClient={signedIn} fetch={fetch} />)
  expect(await screen.findByRole('link', { name: /set up your week/i })).toBeVisible()
})

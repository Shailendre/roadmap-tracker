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

describe('App wiring (T027)', () => {
  it('a signed-in learner sees the shell and can reach Settings', async () => {
    render(<App authClient={signedIn} />)
    expect(await screen.findByRole('banner')).toHaveTextContent('Learning Tracker')
    await userEvent.click(screen.getByRole('link', { name: 'Settings' }))
    expect(await screen.findByText('Signed in as me@example.com')).toBeVisible()
  })
})

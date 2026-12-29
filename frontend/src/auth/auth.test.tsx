import { act, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { AuthProvider, useAuth } from './AuthProvider'
import { RequireAuth } from './RequireAuth'
import type { AuthClient, Session } from './types'

/** In-memory AuthClient: tests drive sign-in by calling `emit`. */
function fakeAuth(initial: Session | null = null) {
  let listener: (s: Session | null) => void = () => {}
  const client: AuthClient & { emit: (s: Session | null) => void } = {
    getSession: vi.fn(async () => initial),
    onChange: (cb) => {
      listener = cb
      return () => {}
    },
    sendMagicLink: vi.fn(async () => {}),
    signOut: vi.fn(async () => listener(null)),
    emit: (s) => listener(s),
  }
  return client
}

const ME: Session = { accessToken: 'jwt-1', email: 'me@example.com' }

function SignOut() {
  const { signOut } = useAuth()
  return <button onClick={() => void signOut()}>Sign out</button>
}

function renderGuarded(client: AuthClient) {
  return render(
    <AuthProvider client={client}>
      <RequireAuth>
        <p>private content</p>
        <SignOut />
      </RequireAuth>
    </AuthProvider>,
  )
}

describe('auth guard and magic-link login (T027, R5)', () => {
  it('shows the sign-in form when signed out', async () => {
    renderGuarded(fakeAuth())
    expect(await screen.findByRole('heading', { name: /sign in/i })).toBeVisible()
    expect(screen.queryByText('private content')).toBeNull()
  })

  it('sends a magic link and says to check email', async () => {
    const client = fakeAuth()
    renderGuarded(client)
    await userEvent.type(await screen.findByLabelText(/email/i), ' Me@Example.com ')
    await userEvent.click(screen.getByRole('button', { name: /send.*link/i }))
    expect(client.sendMagicLink).toHaveBeenCalledWith('me@example.com')
    expect(await screen.findByText(/check your email/i)).toBeVisible()
  })

  it('shows a plain error when the link cannot be sent', async () => {
    const client = fakeAuth()
    client.sendMagicLink = vi.fn(async () => {
      throw new Error('rate limited')
    })
    renderGuarded(client)
    await userEvent.type(await screen.findByLabelText(/email/i), 'me@example.com')
    await userEvent.click(screen.getByRole('button', { name: /send.*link/i }))
    expect(await screen.findByRole('alert')).toHaveTextContent(/couldn.t send/i)
  })

  it('shows the app once signed in, and the form again after sign-out', async () => {
    const client = fakeAuth()
    renderGuarded(client)
    await screen.findByRole('heading', { name: /sign in/i })
    act(() => client.emit(ME))
    expect(await screen.findByText('private content')).toBeVisible()
    await userEvent.click(screen.getByRole('button', { name: /sign out/i }))
    expect(await screen.findByRole('heading', { name: /sign in/i })).toBeVisible()
  })

  it('restores an existing session without showing the form', async () => {
    renderGuarded(fakeAuth(ME))
    expect(await screen.findByText('private content')).toBeVisible()
  })
})

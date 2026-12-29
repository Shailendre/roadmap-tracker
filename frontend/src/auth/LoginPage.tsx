import { useState, type FormEvent } from 'react'
import { useAuth } from './AuthProvider'
import './LoginPage.css'

type State = { kind: 'idle' } | { kind: 'sending' } | { kind: 'sent'; email: string } | { kind: 'error' }

export function LoginPage() {
  const { sendMagicLink } = useAuth()
  const [email, setEmail] = useState('')
  const [state, setState] = useState<State>({ kind: 'idle' })

  async function submit(e: FormEvent) {
    e.preventDefault()
    const clean = email.trim().toLowerCase()
    setState({ kind: 'sending' })
    try {
      await sendMagicLink(clean)
      setState({ kind: 'sent', email: clean })
    } catch {
      setState({ kind: 'error' })
    }
  }

  return (
    <main className="login">
      <h1>Sign in</h1>
      {state.kind === 'sent' ? (
        <p role="status">
          Check your email. We sent a sign-in link to <strong>{state.email}</strong>. Open it on this device.
        </p>
      ) : (
        <form onSubmit={submit} className="login__form">
          <label htmlFor="login-email">Email</label>
          <input
            id="login-email"
            type="email"
            autoComplete="email"
            inputMode="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
          <button type="submit" disabled={state.kind === 'sending'}>
            {state.kind === 'sending' ? 'Sending…' : 'Send me a sign-in link'}
          </button>
          {state.kind === 'error' && (
            <p role="alert" className="login__error">
              We couldn't send the link. Check the address and try again in a minute.
            </p>
          )}
        </form>
      )}
    </main>
  )
}

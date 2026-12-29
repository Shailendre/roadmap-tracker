import { useAuth } from '../auth/AuthProvider'

/** Settings screen. Profile and availability arrive with US1 (T033 onwards). */
export function Settings() {
  const { session, signOut } = useAuth()
  return (
    <section>
      <h1>Settings</h1>
      {session?.email && <p>Signed in as {session.email}</p>}
      <button type="button" onClick={() => void signOut()}>
        Sign out
      </button>
    </section>
  )
}

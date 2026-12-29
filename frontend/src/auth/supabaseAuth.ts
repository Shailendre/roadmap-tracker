import { createClient, type Session as SbSession } from '@supabase/supabase-js'
import type { AuthClient, Session } from './types'

const toSession = (s: SbSession | null): Session | null =>
  s ? { accessToken: s.access_token, email: s.user.email ?? null } : null

/** Supabase Auth with an email magic link (R5). The anon/publishable key is public by design. */
export function supabaseAuth(url: string, anonKey: string): AuthClient {
  const sb = createClient(url, anonKey, {
    auth: { flowType: 'pkce', persistSession: true, autoRefreshToken: true, detectSessionInUrl: true },
  })
  return {
    async getSession() {
      const { data } = await sb.auth.getSession()
      return toSession(data.session)
    },
    onChange(cb) {
      const { data } = sb.auth.onAuthStateChange((_event, session) => cb(toSession(session)))
      return () => data.subscription.unsubscribe()
    },
    async sendMagicLink(email) {
      const { error } = await sb.auth.signInWithOtp({
        email,
        options: { emailRedirectTo: window.location.origin, shouldCreateUser: true },
      })
      if (error) throw error
    },
    async signOut() {
      await sb.auth.signOut()
    },
  }
}

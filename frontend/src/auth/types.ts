/** What the app needs from an auth provider. Supabase implements it; tests use a fake. */
export type Session = { accessToken: string; email: string | null }

export interface AuthClient {
  getSession(): Promise<Session | null>
  /** Subscribe to sign-in, sign-out and token refresh. Returns an unsubscribe function. */
  onChange(cb: (session: Session | null) => void): () => void
  sendMagicLink(email: string): Promise<void>
  signOut(): Promise<void>
}

/** Build-time settings. Only VITE_* values reach the browser, and none of them are secrets. */
export type Config = { supabaseUrl: string; supabaseAnonKey: string }

export function readConfig(env: Record<string, string | undefined> = import.meta.env): Config | null {
  const supabaseUrl = env.VITE_SUPABASE_URL?.trim()
  const supabaseAnonKey = env.VITE_SUPABASE_ANON_KEY?.trim()
  return supabaseUrl && supabaseAnonKey ? { supabaseUrl, supabaseAnonKey } : null
}

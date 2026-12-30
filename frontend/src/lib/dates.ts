import { DAY_NAMES } from './days'

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'] as const

/** "2027-01-09" → "Sat 9 Jan" (or "Sat 9 Jan 2027"). A calendar date: no time zone involved. */
export function formatDate(iso: string, { year = false }: { year?: boolean } = {}): string {
  const [y, m, d] = iso.split('-').map(Number)
  const weekday = (new Date(Date.UTC(y, m - 1, d)).getUTCDay() + 6) % 7 // Monday = 0
  return `${DAY_NAMES[weekday]} ${d} ${MONTHS[m - 1]}${year ? ` ${y}` : ''}`
}

/** 210 → "3 h 30 min", 180 → "3 h", 45 → "45 min". */
export function formatMinutes(total: number): string {
  const h = Math.floor(total / 60)
  const min = total % 60
  if (h === 0) return `${min} min`
  return min === 0 ? `${h} h` : `${h} h ${min} min`
}

export const DAY_NAMES = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'] as const

/** [0,1,2,3,4] → "Mon–Fri"; [5,6] → "Sat, Sun"; [0,2,4] → "Mon, Wed, Fri". */
export function formatDays(days: number[]): string {
  const sorted = [...days].sort((a, b) => a - b)
  const isRun = sorted.length >= 3 && sorted.every((d, i) => i === 0 || d === sorted[i - 1] + 1)
  if (isRun) return `${DAY_NAMES[sorted[0]]}–${DAY_NAMES[sorted[sorted.length - 1]]}`
  return sorted.map((d) => DAY_NAMES[d]).join(', ')
}

/** Monday of the week containing `d`, as YYYY-MM-DD (local calendar). */
export function mondayOf(d: Date): string {
  const copy = new Date(d.getFullYear(), d.getMonth(), d.getDate())
  copy.setDate(copy.getDate() - ((copy.getDay() + 6) % 7))
  const mm = String(copy.getMonth() + 1).padStart(2, '0')
  const dd = String(copy.getDate()).padStart(2, '0')
  return `${copy.getFullYear()}-${mm}-${dd}`
}

/** MO-2 sentence; mirrors backend app/domain/intention.py (same test cases on both sides). */
const CUE_STARTS = ['after ', 'when ', 'once ', 'as soon as ', 'before ', 'while ']
const PLACE_STARTS = ['at ', 'in ', 'on ', 'from ', 'by ', 'near ']

export function clock12h(hhmm: string): string {
  const [h, m] = hhmm.split(':').map(Number)
  return `${h % 12 || 12}:${String(m).padStart(2, '0')} ${h < 12 ? 'am' : 'pm'}`
}

export function intention(cue: string | null, at: string, place: string | null): string {
  let c = (cue ?? '').trim()
  let p = (place ?? '').trim()
  const when = `at ${clock12h(at)}`
  let head: string
  if (c) {
    if (!CUE_STARTS.some((s) => c.toLowerCase().startsWith(s))) c = `after ${c}`
    head = `${c[0].toUpperCase()}${c.slice(1)}, ${when}`
  } else {
    head = when[0].toUpperCase() + when.slice(1)
  }
  if (p && !PLACE_STARTS.some((s) => p.toLowerCase().startsWith(s))) p = `at ${p}`
  return `${head}, I will study${p ? ` ${p}` : ''}`
}

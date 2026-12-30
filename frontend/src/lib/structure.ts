/** The structure editor's model and its pure edits (US3-2): split, merge, move. */
export type MissionDraft = {
  id?: string | null
  title: string
  full_version: string
  ten_min_version: string
  finish_criteria: string
  est_minutes: number
  optional: boolean
  duration_basis?: 'estimated' | 'measured'
}
export type StationDraft = {
  id?: string | null
  title: string
  project_title: string
  project_description: string
  missions: MissionDraft[]
}

export const MAX_MINUTES = 600
export const MIN_MINUTES = 5

export const blankMission = (): MissionDraft => ({
  title: '', full_version: '', ten_min_version: '', finish_criteria: '', est_minutes: 30, optional: false,
})
export const blankStation = (): StationDraft => ({
  title: '', project_title: '', project_description: '', missions: [blankMission()],
})

export function move<T>(list: T[], from: number, to: number): T[] {
  if (to < 0 || to >= list.length) return list
  const next = [...list]
  const [item] = next.splice(from, 1)
  next.splice(to, 0, item)
  return next
}

/** Split a mission in two halves. The first keeps its identity; the second is new. */
export function split(missions: MissionDraft[], i: number): MissionDraft[] {
  const m = missions[i]
  const first = Math.max(MIN_MINUTES, Math.ceil(m.est_minutes / 2))
  const second = Math.max(MIN_MINUTES, m.est_minutes - first)
  return [
    ...missions.slice(0, i),
    { ...m, title: `${m.title} (part 1)`, est_minutes: first },
    { ...m, id: null, title: `${m.title} (part 2)`, est_minutes: second, duration_basis: 'estimated' },
    ...missions.slice(i + 1),
  ]
}

/** Merge a mission with the next one. The first keeps its identity; the second goes. */
export function mergeWithNext(missions: MissionDraft[], i: number): MissionDraft[] {
  const a = missions[i]
  const b = missions[i + 1]
  if (!b) return missions
  const merged: MissionDraft = {
    ...a,
    title: `${a.title} + ${b.title}`,
    full_version: `${a.full_version}\n${b.full_version}`,
    finish_criteria: `${a.finish_criteria}; ${b.finish_criteria}`,
    est_minutes: Math.min(MAX_MINUTES, a.est_minutes + b.est_minutes),
    optional: a.optional && b.optional,
  }
  return [...missions.slice(0, i), merged, ...missions.slice(i + 2)]
}

export const totalMinutes = (stations: StationDraft[]) =>
  stations.reduce((sum, s) => sum + s.missions.reduce((t, m) => t + (Number(m.est_minutes) || 0), 0), 0)

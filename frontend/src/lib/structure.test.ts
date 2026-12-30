import { describe, expect, it } from 'vitest'
import { mergeWithNext, move, split, totalMinutes, type MissionDraft } from './structure'

const m = (title: string, est_minutes = 60, id: string | null = title): MissionDraft => ({
  id, title, full_version: `${title} full`, ten_min_version: `${title} 10`, finish_criteria: `${title} done`,
  est_minutes, optional: false,
})

describe('structure edits (US3-2)', () => {
  it('splits into two halves; the first keeps the id', () => {
    const [a, b] = split([m('Boxes', 61)], 0)
    expect([a.id, a.title, a.est_minutes]).toEqual(['Boxes', 'Boxes (part 1)', 31])
    expect([b.id, b.title, b.est_minutes]).toEqual([null, 'Boxes (part 2)', 30])
    expect(b.ten_min_version).toBe('Boxes 10')
  })

  it('never splits below 5 minutes', () => {
    const parts = split([m('Tiny', 6)], 0)
    expect(parts.map((p) => p.est_minutes)).toEqual([5, 5])
  })

  it('merges with the next one, keeping the first id and capping at 600', () => {
    const out = mergeWithNext([m('A', 400), m('B', 300), m('C')], 0)
    expect(out.map((x) => x.id)).toEqual(['A', 'C'])
    expect(out[0]).toMatchObject({ title: 'A + B', est_minutes: 600, finish_criteria: 'A done; B done' })
    expect(mergeWithNext([m('A')], 0)).toHaveLength(1)
  })

  it('moves within bounds only', () => {
    expect(move(['a', 'b', 'c'], 2, 0)).toEqual(['c', 'a', 'b'])
    expect(move(['a', 'b'], 0, -1)).toEqual(['a', 'b'])
  })

  it('totals minutes', () => {
    expect(totalMinutes([{ id: 's', title: '', project_title: '', project_description: '', missions: [m('A', 30), m('B', 45)] }])).toBe(75)
  })
})

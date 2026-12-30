/** Mirrors backend app/domain/policy.py streak_sentence (US4-2); the same cases are tested on both sides. */
export type StreakRule = 'a_allowance_holds' | 'b_every_miss_resets' | 'c_no_allowance'
export type SkipPeriod = 'week' | 'month' | 'roadmap'

const PERIOD: Record<SkipPeriod, string> = { week: 'a week', month: 'a month', roadmap: 'for this whole roadmap' }
const KEPT = 'Your best streak is always kept.'

export function streakSentence(rule: StreakRule, skips: number, period: SkipPeriod): string {
  if (rule === 'b_every_miss_resets') return `Every missed day restarts your streak. ${KEPT}`
  if (rule === 'c_no_allowance') return `There are no skips: every missed day restarts your streak. ${KEPT}`
  if (skips === 0) return `If you miss a day, your streak restarts. ${KEPT}`
  const n = skips === 1 ? '1 skip' : `${skips} skips`
  return `You have ${n} ${PERIOD[period]}. If you miss a day without using a skip, your streak restarts. ${KEPT}`
}

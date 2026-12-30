import { describe, expect, it } from 'vitest'
import { streakSentence } from './streak'

const KEPT = 'Your best streak is always kept.'
const MISS = 'If you miss a day without using a skip, your streak restarts.'

describe('streak sentence (same cases as backend test_streak_sentence.py)', () => {
  it.each([
    ['a_allowance_holds', 2, 'month', `You have 2 skips a month. ${MISS} ${KEPT}`],
    ['a_allowance_holds', 1, 'week', `You have 1 skip a week. ${MISS} ${KEPT}`],
    ['a_allowance_holds', 5, 'roadmap', `You have 5 skips for this whole roadmap. ${MISS} ${KEPT}`],
    ['a_allowance_holds', 0, 'month', `If you miss a day, your streak restarts. ${KEPT}`],
    ['b_every_miss_resets', 2, 'month', `Every missed day restarts your streak. ${KEPT}`],
    ['c_no_allowance', 0, 'month', `There are no skips: every missed day restarts your streak. ${KEPT}`],
  ] as const)('%s, %i a %s', (rule, n, period, sentence) => {
    expect(streakSentence(rule, n, period)).toBe(sentence)
  })
})

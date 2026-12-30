import { describe, expect, it } from 'vitest'
import { formatDate, formatMinutes } from './dates'

describe('dates', () => {
  it('names the weekday of a calendar date, in any time zone', () => {
    expect(formatDate('2027-01-04')).toBe('Mon 4 Jan')
    expect(formatDate('2027-01-09', { year: true })).toBe('Sat 9 Jan 2027')
    expect(formatDate('2028-02-29')).toBe('Tue 29 Feb')
  })
  it('writes minutes as hours and minutes', () => {
    expect([formatMinutes(45), formatMinutes(180), formatMinutes(210), formatMinutes(0)]).toEqual(
      ['45 min', '3 h', '3 h 30 min', '0 min'])
  })
})

import { describe, expect, it } from 'vitest'
import { intention } from './intention'

// Same cases as backend/tests/unit/domain/test_intention.py: the two must agree.
describe('intention sentence (MO-2)', () => {
  it.each([
    ['After dinner', '20:30', 'at my desk', 'After dinner, at 8:30 pm, I will study at my desk'],
    ['dinner', '20:00', 'my desk', 'After dinner, at 8:00 pm, I will study at my desk'],
    ['When I get home', '19:45', 'in the library', 'When I get home, at 7:45 pm, I will study in the library'],
    [null, '09:00', 'at the café', 'At 9:00 am, I will study at the café'],
    ['After my run', '12:00', null, 'After my run, at 12:00 pm, I will study'],
    ['  ', '00:30', ' ', 'At 12:30 am, I will study'],
  ])('%s / %s / %s', (cue, at, place, sentence) => {
    expect(intention(cue, at, place)).toBe(sentence)
  })
})

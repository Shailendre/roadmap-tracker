/** T075: the whole wizard with recorded AI answers (SC-001 time on task, SC-002 test 1, US6-4). */
import { expect, test } from '@playwright/test'
import { roadmap, rulesToAccept, signIn, weekAndSlots } from './fullstack'

const BACKEND = process.env.E2E_API_AI
const EMAIL = process.env.E2E_EMAIL_AI ?? ''
test.skip(!BACKEND, 'needs the full stack: npm run e2e:full')

const AIENG = `AIENG1000x roadmap
1. Python for AI engineers
2. Calling LLM APIs
3. Embeddings and RAG
4. Agents and tools`

test('with AI: a pasted roadmap to an accepted plan in under 10 minutes', async ({ page }) => {
  test.setTimeout(600_000)
  const started = Date.now()
  await signIn(page, BACKEND!, EMAIL)
  const slots = await weekAndSlots(page)
  // Test 1 (SC-002): 9:30-18:30 office with a 1-hour commute: no working-day slot before 7:30 pm.
  for (const s of slots.filter((s) => s.startsWith('Working days'))) {
    expect(s.split('@ ')[1] >= '19:30', s).toBe(true)
  }
  await roadmap(page, AIENG)

  await page.getByRole('button', { name: /break it down with ai/i }).click()
  await expect(page.getByLabel('Station name').first()).toBeVisible({ timeout: 60_000 })
  await expect(page.getByText('estimated').first()).toBeVisible()
  await page.getByRole('button', { name: /save missions/i }).click()

  const name = await rulesToAccept(page, async (p) => {
    const first = p.getByRole('radio', { name: /professor agenty/i })
    await first.check()
    return 'Professor Agenty'
  })
  await expect(page.locator('.roadmap-header__instructor')).toHaveText(name) // US6-4
  const minutes = (Date.now() - started) / 60_000
  console.log(`time on task (scripted): ${minutes.toFixed(2)} min`)
  expect(minutes).toBeLessThan(10) // SC-001
})

/** T074: the whole wizard with no AI (NullLLM) reaches an accepted plan (SC-005, constitution V). */
import { expect, test } from '@playwright/test'
import { roadmap, rulesToAccept, signIn, weekAndSlots } from './fullstack'

const BACKEND = process.env.E2E_API_NULL
const EMAIL = process.env.E2E_EMAIL_NULL ?? ''
test.skip(!BACKEND, 'needs the full stack: npm run e2e:full')

test('no AI: by hand from an empty account to an accepted plan', async ({ page }) => {
  test.setTimeout(120_000)
  await signIn(page, BACKEND!, EMAIL)
  await weekAndSlots(page)
  await roadmap(page, 'Python basics, then calling LLM APIs')

  await page.getByRole('button', { name: /enter it by hand/i }).click()
  await page.getByLabel('Station name').fill('Basics')
  await page.getByLabel('Project to show at the end').fill('A CLI chat bot')
  await page.getByRole('textbox', { name: 'Mission', exact: true }).fill('Python refresher')
  await page.getByLabel('Minutes', { exact: true }).fill('45')
  await page.getByLabel('10-minute version').fill('Read one chapter section')
  await page.getByLabel('Full version').fill('Work through the chapter and its exercises')
  await page.getByLabel('Done when').fill('All exercises run')
  await page.getByRole('button', { name: /save missions/i }).click()

  const name = await rulesToAccept(page, async (p) => {
    await expect(p.getByText(/no name ideas right now/i)).toBeVisible()
    await p.getByLabel(/type a name/i).fill('Ms. Patience')
    return 'Ms. Patience'
  })
  await expect(page.getByRole('status')).toContainText(`with ${name}`)
  await expect(page.locator('.roadmap-header__instructor')).toHaveText(name)
})

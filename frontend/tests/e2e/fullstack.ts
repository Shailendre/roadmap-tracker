/** Full-stack e2e helpers: a real sign-in through local Supabase + Mailpit, and the app's /api
 * calls sent to a throwaway backend. Run through `npm run e2e:full` (tests/e2e/full-stack.sh). */
import { expect, type Page } from '@playwright/test'

const MAILPIT = process.env.MAILPIT_URL ?? 'http://127.0.0.1:54324'

async function magicLink(email: string, since: Date): Promise<string> {
  for (let i = 0; i < 60; i++) {
    const list = await (await fetch(`${MAILPIT}/api/v1/search?query=to:${encodeURIComponent(email)}`)).json()
    const msg = (list.messages ?? []).find((m: { Created: string }) => new Date(m.Created) >= since)
    if (msg) {
      const full = await (await fetch(`${MAILPIT}/api/v1/message/${msg.ID}`)).json()
      const m = String(full.Text || full.HTML).match(/https?:\/\/[^\s"'<>]+verify[^\s"'<>]+/)
      if (m) return m[0].replace(/&amp;/g, '&')
    }
    await new Promise((r) => setTimeout(r, 250))
  }
  throw new Error('no magic link arrived')
}

/** Point /api at `backend`, then sign in for real as `email` (the backend's allowed one). */
export async function signIn(page: Page, backend: string, email: string) {
  page.setDefaultTimeout(20_000) // a stuck step fails fast instead of eating the test timeout
  await page.route('**/api/**', (route) => {
    const url = new URL(route.request().url())
    return route.continue({ url: `${backend}${url.pathname}${url.search}` })
  })
  await page.goto('/setup')
  const since = new Date(Date.now() - 2000)
  await page.getByLabel('Email').fill(email)
  await page.getByRole('button', { name: /send me a sign-in link/i }).click()
  await page.goto(await magicLink(email, since))
  await expect(page.getByRole('banner').first()).toBeVisible()
}

/** Steps 1-2: an office week (Mon-Fri 9:30-18:30, 60 min commute), then keep every suggested slot. */
export async function weekAndSlots(page: Page) {
  await page.goto('/setup')
  await page.getByRole('radio', { name: /professional/i }).check()
  const office = page.getByRole('group', { name: 'Office days' })
  // The chip's checkbox is visually hidden; tap the chip, as a person would.
  for (const d of ['Mon', 'Tue', 'Wed', 'Thu', 'Fri']) await office.getByText(d, { exact: true }).click()
  for (const d of ['Mon', 'Fri']) await expect(office.getByLabel(d)).toBeChecked()
  await page.getByLabel('Office starts').fill('09:30')
  await page.getByLabel('Office ends').fill('18:30')
  await page.getByLabel(/commute/i).fill('60')
  await page.getByRole('button', { name: /save my week/i }).click()
  await expect(page.getByRole('heading', { name: /when will you study/i })).toBeVisible()
  const times: string[] = []
  const keep = page.getByRole('button', { name: /keep this slot/i })
  await expect(keep.first()).toBeVisible()
  while ((await keep.count()) > 0) {
    const card = page.locator('article.card').first()
    times.push(`${await card.locator('h2').textContent()} @ ${await card.getByLabel('Time').inputValue()}`)
    await keep.first().click()
    await expect(page.locator('ul.kept li')).toHaveCount(times.length)
  }
  await page.getByRole('link', { name: /next: your roadmap/i }).click()
  return times
}

export async function roadmap(page: Page, raw: string) {
  await page.getByLabel(/your goal/i).fill('Ship an AI agent feature at work')
  await page.getByLabel(/your roadmap: paste/i).fill(raw)
  await page.getByRole('radio', { name: /technical/i }).check()
  await page.getByLabel(/why does this matter/i).fill('To lead the AI work on my team')
  await page.getByRole('button', { name: /save and continue/i }).click()
  await expect(page.getByRole('heading', { name: /break it into missions/i })).toBeVisible()
  return page.url().split('/').pop()!
}

/** Steps 4-7: rules, finish date, instructor, review and Accept. */
export async function rulesToAccept(page: Page, pickName: (page: Page) => Promise<string>) {
  await page.getByRole('link', { name: /next: your plan rules/i }).click()
  for (const name of [/daily targets/i, /study slots/i, /^skips$/i, /streak rule/i, /quiz floor/i, /learning time/i]) {
    const box = page.getByRole('group', { name }).getByRole('checkbox', { name: /looks right/i })
    if (!(await box.isChecked())) await box.check()
  }
  await page.getByRole('button', { name: /save my plan rules/i }).click()
  await page.getByRole('link', { name: /next: your finish date/i }).click()
  await expect(page.getByRole('heading', { name: /finish around/i })).toBeVisible()
  await page.getByRole('link', { name: /next: your instructor/i }).click()
  const name = await pickName(page)
  await page.getByRole('button', { name: /save my instructor/i }).click()
  await page.getByRole('link', { name: /next: review your plan/i }).click()
  await expect(page.getByRole('heading', { name: /review your plan/i })).toBeVisible()
  await page.getByRole('button', { name: /accept this plan/i }).click()
  await expect(page.getByRole('status')).toContainText(/plan accepted\. first session:/i)
  return name
}

import { expect, test } from '@playwright/test'

test('the app shell loads on a phone-sized screen', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('banner')).toContainText('Learning Tracker')
  await page.getByRole('link', { name: 'Journal' }).click()
  await expect(page.getByRole('heading', { name: 'Journal' })).toBeVisible()
})

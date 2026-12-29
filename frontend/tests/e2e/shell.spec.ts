import { expect, test } from '@playwright/test'

test('signed out, the app asks for a magic link (phone-sized screen)', async ({ page }) => {
  await page.goto('/journal')
  await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible()
  await expect(page.getByLabel('Email')).toBeVisible()
  await expect(page.getByRole('button', { name: /send me a sign-in link/i })).toBeEnabled()
})

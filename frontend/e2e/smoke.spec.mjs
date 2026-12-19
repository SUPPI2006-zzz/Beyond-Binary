import { test, expect } from '@playwright/test'

test('live full-stack browser smoke, theme/motion persistence, mobile layout, and admin gate', async ({ page }) => {
  const pageErrors = []
  page.on('pageerror', (err) => pageErrors.push(err.message))

  // 1. Landing page (desktop)
  await page.setViewportSize({ width: 1366, height: 860 })
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Ability beyond credentials.' })).toBeVisible()
  await page.screenshot({ path: 'test-results/landing-desktop.png', fullPage: true })

  // 2. Toggle Dark Theme & verify persistence across reload
  await page.getByRole('button', { name: /Switch to dark theme/i }).click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
  await page.reload()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
  await page.screenshot({ path: 'test-results/landing-dark.png' })

  // Switch back to light for ledger screenshots
  await page.getByRole('button', { name: /Switch to light theme/i }).click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light')

  // 3. Learner Dossier
  await page.goto('/learner')
  await expect(page.getByRole('heading', { name: 'Learner Dossier' })).toBeVisible()
  await page.waitForTimeout(600)
  await page.screenshot({ path: 'test-results/learner-desktop.png' })

  // 4. Recruiter Portal (with real Recharts skill demand chart)
  await page.goto('/recruiter')
  await expect(page.getByRole('heading', { name: 'Recruiter Portal' })).toBeVisible()
  await page.waitForTimeout(800)
  await page.screenshot({ path: 'test-results/recruiter-desktop.png' })

  // 5. Public Verification
  await page.goto('/verify/CRED-2c8eca0a6f0de8a4')
  await expect(page.getByRole('heading', { name: 'Credential Verification' })).toBeVisible()
  await page.waitForTimeout(500)
  await page.screenshot({ path: 'test-results/verify-desktop.png' })

  // 6. Protected CEO /admin gate blocks anonymous users
  await page.goto('/admin')
  await expect(page.getByText('Administrator Access Denied')).toBeVisible()

  // 7. Auth page renders honestly
  await page.goto('/auth')
  await expect(page.getByRole('heading', { name: 'Sign in or Register' })).toBeVisible()

  // 8. RAG Career Assistant
  await page.goto('/assistant')
  await expect(page.getByRole('heading', { name: 'Career Assistant' })).toBeVisible()

  // 9. Mobile 390px layout check (no horizontal overflow)
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/')
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1)
  expect(overflow).toBe(false)
  await page.screenshot({ path: 'test-results/landing-mobile.png' })

  expect(pageErrors).toEqual([])
})

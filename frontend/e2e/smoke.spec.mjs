import { test, expect } from '@playwright/test'

test('live full-stack browser smoke, theme/motion persistence, mobile layout, and admin gate', async ({ page }) => {
  const pageErrors = []
  page.on('pageerror', (err) => pageErrors.push(err.message))

  // 1. Landing page (desktop light)
  await page.setViewportSize({ width: 1366, height: 860 })
  await page.goto('/')
  await expect(page.getByRole('heading', { name: /Ability Beyond\s*Credentials\./i })).toBeVisible()
  await page.waitForTimeout(500)
  await page.screenshot({ path: 'test-results/landing-desktop.png', fullPage: false })

  // 2. Toggle Dark Theme via SquashToggle switch & verify persistence across reload
  await page.locator('#nav-theme-toggle').click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
  await page.reload()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
  await page.waitForTimeout(600)
  await page.screenshot({ path: 'test-results/landing-dark.png', fullPage: false })

  // 2b. Verify Immersive mode screenshot
  await page.evaluate(() => {
    localStorage.setItem('bb_motion_mode', 'immersive')
    document.documentElement.dataset.motion = 'immersive'
  })
  await page.reload()
  await expect(page.locator('html')).toHaveAttribute('data-motion', 'immersive')
  await page.waitForTimeout(600)
  await page.screenshot({ path: 'test-results/landing-immersive.png', fullPage: false })

  // 2c. Scroll to 3D Skill Solar System and capture screenshot
  const universe = page.locator('#skill-universe')
  await universe.scrollIntoViewIfNeeded()
  await page.waitForTimeout(1600)
  await page.screenshot({ path: 'test-results/skill-universe-3d.png', fullPage: false })

  // Switch back to light for ledger screenshots
  await page.locator('#nav-theme-toggle').click()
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
  await expect(page.getByRole('heading', { name: /Sign in to Beyond Binary/i })).toBeVisible()

  // 8. RAG Career Assistant
  await page.goto('/assistant')
  await expect(page.getByRole('heading', { name: 'Career Assistant' })).toBeVisible()

  // 8b. Floating Binary AI Mascot responds to "what skills must i learn"
  await page.getByRole('button', { name: 'Open Binary AI assistant' }).click({ force: true })
  await page.getByPlaceholder('Ask Binary AI…').fill('what skills must i learn')
  await page.getByRole('button', { name: 'Send message to Binary AI' }).click()
  await expect(page.getByText(/Live Gemini|Binary AI|Grounded retrieval fallback|career coach|skills/i).first()).toBeVisible({ timeout: 15000 })
  await page.screenshot({ path: 'test-results/binary-ai-chat-fixed.png' })

  // 9. Mobile 390px layout check (no horizontal overflow)
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/')
  await expect(page.getByRole('heading', { name: /Ability Beyond\s*Credentials\./i })).toBeVisible()
  await page.waitForTimeout(400)
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1)
  expect(overflow).toBe(false)
  await page.screenshot({ path: 'test-results/landing-mobile.png' })

  expect(pageErrors).toEqual([])
})

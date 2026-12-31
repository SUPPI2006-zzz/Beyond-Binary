import { test, expect } from '@playwright/test'

test('Phase 5.5 Interactive Skill Games Studio, Privacy Audit, Dark/Light & Responsive Layout', async ({ page }) => {
  const pageErrors = []
  page.on('pageerror', (err) => pageErrors.push(err.message))

  await page.setViewportSize({ width: 1366, height: 800 })
  await page.goto('/games')
  await expect(page.getByRole('heading', { name: /Interactive Skill Games Studio/i })).toBeVisible({ timeout: 10000 })
  await expect(page.getByText(/Games award practice XP only/i)).toBeVisible()

  // Select Logic Gate & Binary Puzzle and submit answer for R1, then advance to R2
  await page.getByRole('button', { name: /Logic Gate & Binary Puzzle/i }).click()
  await page.getByLabel('1', { exact: true }).check()
  await page.getByRole('button', { name: /Check Answer/i }).click()
  await expect(page.getByText(/PASSED · Score 100%/i)).toBeVisible({ timeout: 10000 })
  await page.getByRole('button', { name: /Next Round/i }).click()
  await page.getByLabel('1000', { exact: true }).check()
  await page.getByRole('button', { name: /Check Answer/i }).click()
  await expect(page.getByText(/PASSED · Score 100%/i)).toBeVisible({ timeout: 10000 })

  // Toggle dark mode & verify /privacy unified audit
  await page.locator('#nav-theme-toggle').click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
  await page.goto('/privacy')
  await expect(page.getByText(/Unified Privacy & Consent Audit/i)).toBeVisible({ timeout: 10000 })

  // Restore light mode & verify responsive viewports (1280, 1024, 768, 390)
  await page.locator('#nav-theme-toggle').click()
  for (const vp of [
    { width: 1280, height: 800 },
    { width: 1024, height: 768 },
    { width: 768, height: 1024 },
    { width: 390, height: 844 },
  ]) {
    await page.setViewportSize(vp)
    await page.goto('/games')
    await expect(page.getByRole('heading', { name: /Interactive Skill Games Studio/i })).toBeVisible()
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 2)
    expect(overflow, `Overflow at ${vp.width}px`).toBe(false)
  }

  expect(pageErrors).toEqual([])
})

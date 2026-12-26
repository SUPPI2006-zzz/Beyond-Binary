import { test, expect } from '@playwright/test'

test('Phase 2 adaptive assessment, variants, coding playground, integrity opt-in, calibration UI & responsive layout', async ({ page }) => {
  const pageErrors = []
  page.on('pageerror', (err) => pageErrors.push(err.message))

  // 1. Desktop /assessment workflow (Light + Dark)
  await page.setViewportSize({ width: 1280, height: 800 })
  await page.goto('/assessment')
  await expect(page.getByRole('heading', { name: 'Adaptive Assessment' })).toBeVisible()
  await expect(page.getByText(/Accessibility Engine:/i)).toBeVisible()

  // Preview topological & greedy schedule
  await page.getByRole('button', { name: /Preview Greedy Schedule/i }).click()
  await expect(page.getByText(/Prerequisite-Aware Greedy Schedule/i)).toBeVisible({ timeout: 10000 })

  // Run Coding Playground static check
  await page.getByRole('button', { name: /Run Static Check/i }).click()
  await expect(page.getByText(/Simulated Static/i).first()).toBeVisible({ timeout: 10000 })

  // Toggle Dark Mode & run an adaptive variant challenge submission
  await page.locator('#nav-theme-toggle').click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')

  await page.getByRole('button', { name: /Start quick/i }).click()
  await expect(page.getByLabel(/Assessment response/i)).toBeVisible({ timeout: 10000 })
  await expect(page.getByText(/Variant: bb-2026-v1/i)).toBeVisible()

  await page.getByLabel(/Assessment response/i).fill('Even numbers are filtered using modulo n % 2 == 0 and summed across the list; empty list returns 0 as an edge case.')
  await page.getByRole('button', { name: /Submit answer/i }).click()
  await expect(page.getByText(/Latest Explainable Evaluation Report/i)).toBeVisible({ timeout: 10000 })
  await expect(page.getByText(/Evidence Receipt:/i)).toBeVisible()

  // Restore light theme and verify /admin calibration dashboard renders cleanly
  await page.locator('#nav-theme-toggle').click()
  await page.goto('/admin')
  await expect(page.getByRole('heading', { name: 'Reviewer Calibration Dashboard' })).toBeVisible()
  await expect(page.getByText(/Standardized 0–4 Rubric/i)).toBeVisible()

  // Responsive checks across Tablet Portrait & Mobile
  for (const vp of [
    { width: 768, height: 1024 },
    { width: 390, height: 844 },
  ]) {
    await page.setViewportSize(vp)
    for (const r of ['/assessment', '/admin']) {
      await page.goto(r)
      await page.waitForTimeout(300)
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1)
      expect(overflow).toBe(false)
    }
  }

  expect(pageErrors).toEqual([])
})

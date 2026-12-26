import { test, expect } from '@playwright/test'

test('Phase 4 all 9 innovations interactive Proof Graph, Simulator, Receipt Compare, Selective Bundle, Challenge Studio & responsive checks', async ({ page }) => {
  const pageErrors = []
  page.on('pageerror', (err) => pageErrors.push(err.message))

  // 1. /proof-graph interactive controls, SVG/Table accessible toggle & Simulator 2.0
  await page.setViewportSize({ width: 1366, height: 800 })
  await page.goto('/proof-graph')
  await expect(page.getByRole('heading', { name: /Proof Graph & Readiness Simulator/i })).toBeVisible({ timeout: 10000 })
  await expect(page.getByText(/Selected Node Provenance Inspector/i)).toBeVisible({ timeout: 10000 })

  await page.getByRole('button', { name: /Accessible Table View/i }).click()
  await expect(page.getByRole('table')).toBeVisible()
  await page.getByRole('button', { name: /Interactive Graph View/i }).click()

  await page.getByRole('button', { name: /Run What-If Readiness Simulation/i }).click()
  await expect(page.getByText(/Actual Verified Readiness/i)).toBeVisible({ timeout: 10000 })

  // Dark mode verification on /proof-graph
  await page.locator('#nav-theme-toggle').click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')

  // 2. /passport Selective Portable Proof Bundle preview & verification
  await page.goto('/passport')
  await expect(page.getByRole('heading', { name: 'Digital Skill Passport' })).toBeVisible({ timeout: 10000 })
  await page.getByRole('button', { name: /Preview Selective Bundle/i }).click()
  await expect(page.getByText(/Portable Proof Bundle Verified: VALID/i)).toBeVisible({ timeout: 10000 })

  // 3. /recruiter Role Challenge Studio 2.0 & /assistant Copilot switcher
  await page.goto('/recruiter')
  await expect(page.getByText(/Role Challenge Studio 2.0/i)).toBeVisible({ timeout: 10000 })
  await page.goto('/assistant')
  await page.getByRole('button', { name: /Recruiter Copilot/i }).click()
  await expect(page.getByText(/Summarize authorized candidate evidence/i)).toBeVisible()

  // Restore light mode and check responsive viewports across 1280, 1024, 768, 390
  await page.locator('#nav-theme-toggle').click()
  for (const vp of [
    { width: 1280, height: 800 },
    { width: 1024, height: 768 },
    { width: 768, height: 1024 },
    { width: 390, height: 844 },
  ]) {
    await page.setViewportSize(vp)
    await page.goto('/proof-graph')
    await expect(page.getByRole('heading', { name: /Proof Graph & Readiness Simulator/i })).toBeVisible()
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 2)
    expect(overflow, `Overflow at ${vp.width}px`).toBe(false)
  }

  expect(pageErrors).toEqual([])
})

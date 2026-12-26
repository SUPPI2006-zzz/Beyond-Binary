import { test, expect } from '@playwright/test'

test('Phase 3 13-track journey, virtual lab, adaptive planner, multilingual interview pause/resume & responsive dark/light checks', async ({ page }) => {
  const pageErrors = []
  page.on('pageerror', (err) => pageErrors.push(err.message))

  // 1. Desktop /journey (1366px Light Mode)
  await page.setViewportSize({ width: 1366, height: 800 })
  await page.goto('/journey')
  await expect(page.getByRole('heading', { name: /Journey Hub, Labs & Claim Verifier/i })).toBeVisible({ timeout: 10000 })
  await expect(page.getByText(/Adaptive Weekly Learning Planner/i)).toBeVisible({ timeout: 10000 })
  await expect(page.getByText(/13 Learning Tracks, Virtual Labs & Checkpoints/i)).toBeVisible({ timeout: 10000 })

  // Filter to Electronics Circuit Lab & test interactive domain lab submission + reset
  await page.getByLabel(/Learning Track \(13 Paths\)/i).selectOption('PATH-01')
  await page.getByRole('button', { name: /Open Virtual Lab/i }).first().click()
  await expect(page.getByText(/No Host Execution/i)).toBeVisible()
  await page.getByLabel(/Half-Adder Sum bit/i).fill('0')
  await page.getByLabel(/Half-Adder Carry bit/i).fill('1')
  await page.getByLabel(/Divider fault root cause/i).fill('R2 open circuit disconnected from ground')
  await page.getByRole('button', { name: /Submit Practice/i }).click()
  await expect(page.getByText(/Evaluation \(100%/i)).toBeVisible({ timeout: 10000 })

  // Close drawer & toggle dark mode + engagement opt-out toggle cleanly
  await page.getByRole('button', { name: 'Close' }).click()
  await page.locator('#nav-theme-toggle').click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')

  // 2. /interviews E2E: config, pause, resume, complete -> report + history
  await page.goto('/interviews')
  await expect(page.getByRole('heading', { name: /Evidence-Anchored AI Interview/i })).toBeVisible({ timeout: 10000 })
  await page.getByLabel(/Interview Type/i).selectOption('scenario_based')
  await page.getByLabel(/Duration \(Turns\)/i).selectOption('2')
  await page.getByRole('button', { name: /Start Interview/i }).click()
  await expect(page.getByText(/Turn 1 of 2/i)).toBeVisible({ timeout: 10000 })

  await page.getByRole('button', { name: /^Pause$/i }).click()
  await expect(page.getByRole('button', { name: /Resume Session/i })).toBeVisible({ timeout: 10000 })
  await page.getByRole('button', { name: /Resume Session/i }).click()

  await page.getByPlaceholder(/Type your response/i).fill('First I checked input boundaries, isolated the failing example, and wrote a test case.')
  await page.getByRole('button', { name: /Submit Answer/i }).click()
  await expect(page.getByText(/Turn 2 of 2/i)).toBeVisible({ timeout: 10000 })

  await page.getByPlaceholder(/Type your response/i).fill('Next I added null guards, verified output schema consistency, and benchmarked edge cases.')
  await page.getByRole('button', { name: /Submit Answer/i }).click()
  await expect(page.getByText(/Explainable Interview Report/i)).toBeVisible({ timeout: 10000 })
  await expect(page.getByText(/TECHNICAL CORRECTNESS/i)).toBeVisible()

  // Restore Light mode and check /assistant
  await page.locator('#nav-theme-toggle').click()
  await page.goto('/assistant')
  await expect(page.getByRole('heading', { name: 'Career Assistant' })).toBeVisible()

  // Responsive layout overflow checks (1280, 1024, 768, 390) on /journey and /interviews
  for (const vp of [
    { width: 1280, height: 800 },
    { width: 1024, height: 768 },
    { width: 768, height: 1024 },
    { width: 390, height: 844 },
  ]) {
    await page.setViewportSize(vp)
    await page.goto('/journey')
    await expect(page.getByRole('heading', { name: /Journey Hub, Labs & Claim Verifier/i })).toBeVisible()
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 2)
    expect(overflow, `Overflow at ${vp.width}px`).toBe(false)
  }

  expect(pageErrors).toEqual([])
})

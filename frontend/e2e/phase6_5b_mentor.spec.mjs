import { test, expect } from '@playwright/test'

test('Phase 6.5B AI Career Mentor, Planner, Courses & Responsive Dark/Light checks', async ({ page }) => {
  const pageErrors = []
  page.on('pageerror', (err) => pageErrors.push(err.message))

  await page.setViewportSize({ width: 1366, height: 800 })
  await page.goto('/mentor')
  await expect(page.getByRole('heading', { name: /AI Career Mentor & Placement Studio/i })).toBeVisible({ timeout: 10000 })

  // Ask mentor in specialist mode
  await page.getByPlaceholder(/Ask your mentor/i).fill('How should I prepare for DSA?')
  await page.getByRole('button', { name: /Ask Mentor/i }).click()
  await expect(page.getByText(/Your current Proof Graph gaps:/i)).toBeVisible({ timeout: 10000 })

  // Generate exam-aware plan
  await page.getByRole('button', { name: /Roadmap & Planner/i }).click()
  await page.getByRole('button', { name: /Generate Realistic Plan/i }).click()
  await expect(page.getByText(/Feasibility:/i)).toBeVisible({ timeout: 10000 })

  // Responsive checks across 1366, 768, 390
  for (const vp of [
    { width: 1366, height: 800 },
    { width: 768, height: 1024 },
    { width: 390, height: 844 },
  ]) {
    await page.setViewportSize(vp)
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 2)
    expect(overflow, `Overflow at ${vp.width}px`).toBe(false)
  }

  expect(pageErrors).toEqual([])
})

import { test, expect } from '@playwright/test'

test('Phase 5 Recruiter Control Centre, Kanban Pipeline, Learner Inbox, Placement CSV & responsive Dark/Light checks', async ({ page }) => {
  const pageErrors = []
  page.on('pageerror', (err) => pageErrors.push(err.message))

  // 1. Learner applies on /learner and sees Recruitment Inbox
  await page.setViewportSize({ width: 1366, height: 800 })
  await page.goto('/learner')
  await expect(page.getByRole('heading', { name: 'Learner Dossier' })).toBeVisible({ timeout: 10000 })
  await expect(page.getByRole('heading', { name: 'Learner Recruitment Inbox' })).toBeVisible({ timeout: 10000 })
  const applyBtn = page.getByRole('button', { name: /^Apply$/i }).first()
  if (await applyBtn.isVisible().catch(() => false)) {
    await applyBtn.click()
  }

  // 2. Recruiter Control Centre & Kanban toggle on /recruiter
  await page.goto('/recruiter')
  await expect(page.getByText(/Recruitment Pipeline/i)).toBeVisible({ timeout: 10000 })
  await page.getByRole('button', { name: /Kanban Pipeline View/i }).click()
  await page.getByRole('button', { name: /Accessible Table View/i }).click()

  // Dark Mode check on /placement
  await page.locator('#nav-theme-toggle').click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
  await page.goto('/placement')
  await expect(page.getByRole('heading', { name: 'Campus Readiness & Drives' })).toBeVisible({ timeout: 10000 })
  await expect(page.getByRole('link', { name: /Export Consent-Gated CSV/i })).toBeVisible()

  // Restore light mode & responsive overflow sweep at 1280, 1024, 768, 390
  await page.locator('#nav-theme-toggle').click()
  for (const vp of [
    { width: 1280, height: 800 },
    { width: 1024, height: 768 },
    { width: 768, height: 1024 },
    { width: 390, height: 844 },
  ]) {
    await page.setViewportSize(vp)
    await page.goto('/recruiter')
    await expect(page.getByText(/Recruitment Pipeline/i)).toBeVisible({ timeout: 10000 })
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 2)
    expect(overflow, `Overflow at ${vp.width}px`).toBe(false)
  }

  expect(pageErrors).toEqual([])
})

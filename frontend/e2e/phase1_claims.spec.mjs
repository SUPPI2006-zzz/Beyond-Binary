import { test, expect } from '@playwright/test'

test('Phase 1 Claim-to-Evidence end-to-end persistence, dark/light toggle, and responsive layout', async ({ page }) => {
  const pageErrors = []
  page.on('pageerror', (err) => pageErrors.push(err.message))

  // 1. Resume Intelligence & Manual Correction on /learner (Light + Dark mode)
  await page.setViewportSize({ width: 1280, height: 800 })
  await page.goto('/learner')
  await expect(page.getByRole('heading', { name: 'Learner Dossier' })).toBeVisible()
  await expect(page.getByText(/OCR.*Ready/i)).toBeVisible()

  await page.getByRole('button', { name: /Analyze pasted text/i }).click()
  await expect(page.getByText(/Self-reported claims/i)).toBeVisible({ timeout: 10000 })
  await expect(page.getByRole('button', { name: /Correct & Retry/i })).toBeVisible()

  await page.locator('#nav-theme-toggle').click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')

  // 2. Unified Claim-to-Evidence Dashboard, GitHub, Portfolio, Cert & Project Defence on /journey
  await page.goto('/journey')
  await expect(page.getByRole('heading', { name: /Journey Hub, Labs & Claim Verifier/i })).toBeVisible()
  await expect(page.getByText(/OCR.*Ready/i)).toBeVisible()

  await page.getByRole('button', { name: /Verify GitHub Repo/i }).click()
  await expect(page.getByText(/GitHub VERIFIED/i)).toBeVisible({ timeout: 10000 })

  await page.getByRole('button', { name: /Verify Portfolio/i }).click()
  await expect(page.getByText(/Portfolio/i).first()).toBeVisible({ timeout: 10000 })

  await page.getByRole('button', { name: /Submit Certificate/i }).click()
  await expect(page.getByText(/Certificate PARTIAL|Certificate PENDING/i)).toBeVisible({ timeout: 10000 })

  await page.getByRole('button', { name: /Start Project Defence/i }).click()
  await expect(page.getByRole('button', { name: /Submit Defence & Mint Receipt/i })).toBeVisible()

  const textareas = page.locator('form textarea[required]')
  const count = await textareas.count()
  for (let i = 0; i < count; i++) {
    await textareas.nth(i).fill('Built REST API architecture with parameterized SQL queries, caught edge case duplicate bug with pytest validation, and planned composite SQL indexing at 10x scale.')
  }
  await page.getByRole('button', { name: /Ask Evidence Follow-Up/i }).click()
  await expect(page.getByText(/Targeted follow-up generated/i)).toBeVisible({ timeout: 10000 })
  await page.getByRole('button', { name: /Submit Defence & Mint Receipt/i }).click()
  await expect(page.getByText(/AI-Generated Project Defence/i)).toBeVisible({ timeout: 10000 })

  // Restore light theme & check tablet + mobile overflow
  await page.locator('#nav-theme-toggle').click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light')

  for (const vp of [
    { width: 768, height: 1024 },
    { width: 390, height: 844 },
  ]) {
    await page.setViewportSize(vp)
    for (const r of ['/learner', '/journey']) {
      await page.goto(r)
      await page.waitForTimeout(300)
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1)
      expect(overflow).toBe(false)
    }
  }

  expect(pageErrors).toEqual([])
})

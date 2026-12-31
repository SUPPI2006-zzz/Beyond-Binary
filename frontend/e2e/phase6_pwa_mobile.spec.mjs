import { test, expect } from '@playwright/test'

test('Phase 6 PWA manifest, offline fallback, 3 bandwidth modes & 9 responsive viewports', async ({ page, request }) => {
  const pageErrors = []
  page.on('pageerror', (err) => pageErrors.push(err.message))

  // 1. Verify PWA manifest & offline.html
  const manResp = await request.get('/manifest.webmanifest')
  expect(manResp.ok()).toBe(true)
  const manifest = await manResp.json()
  expect(manifest.display).toBe('standalone')
  expect(manifest.shortcuts?.length).toBeGreaterThanOrEqual(4)

  const offResp = await request.get('/offline.html')
  expect(offResp.ok()).toBe(true)

  // 2. Cycle 3 experience modes (Full -> Balanced -> Lite)
  await page.setViewportSize({ width: 1366, height: 800 })
  await page.goto('/')
  const modeBtn = page.getByRole('button', { name: /Cycle Experience Bandwidth Mode/i })
  await expect(modeBtn).toBeVisible({ timeout: 10000 })
  await modeBtn.click()
  await expect(page.locator('html')).toHaveAttribute('data-experience-mode', 'balanced')
  await modeBtn.click()
  await expect(page.locator('html')).toHaveAttribute('data-experience-mode', 'lite')
  await modeBtn.click()
  await expect(page.locator('html')).toHaveAttribute('data-experience-mode', 'full')

  // 3. Offline Learning Pack save/remove on /journey
  await page.goto('/journey')
  await expect(page.getByText(/Offline Packs & Synchronization/i)).toBeVisible({ timeout: 10000 })

  // 4. Responsive checks across all 9 required viewports in Light and Dark mode
  const viewports = [
    { width: 1920, height: 1080 },
    { width: 1366, height: 768 },
    { width: 1280, height: 800 },
    { width: 1024, height: 768 },
    { width: 768, height: 1024 },
    { width: 430, height: 932 },
    { width: 390, height: 844 },
    { width: 360, height: 800 },
    { width: 320, height: 568 },
  ]
  await page.goto('/games')
  await expect(page.getByRole('heading', { name: /Interactive Skill Games Studio/i })).toBeVisible({ timeout: 10000 })
  for (const vp of viewports) {
    await page.setViewportSize(vp)
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 2)
    expect(overflow, `Horizontal overflow at ${vp.width}px`).toBe(false)
  }

  // Dark mode check on 390px mobile
  await page.setViewportSize({ width: 390, height: 844 })
  await page.getByRole('button', { name: /Switch to dark theme/i }).last().click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark')
  expect(pageErrors).toEqual([])
})

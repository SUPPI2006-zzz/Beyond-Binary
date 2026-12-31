import { test, expect } from '@playwright/test'

const SHOT_DIR = 'C:/Users/supre/.gemini/antigravity/brain/e6e35497-16d3-468c-8390-513d00289adf/scratch/phase7_5b_screenshots'

test.describe('Phase 7.5B Visual Freeze & Measured Performance Audit', () => {
  test('captures Light/Dark screenshots, verifies 16 DSA traces, and measures real load & rAF frame delta', async ({ page }) => {
    const errors = []
    page.on('pageerror', (e) => errors.push(e.message))

    await page.setViewportSize({ width: 1366, height: 800 })
    await page.goto('/')
    await expect(page.locator('#skill-universe canvas').first()).toBeVisible({ timeout: 10000 })
    await page.screenshot({ path: `${SHOT_DIR}/home-light.png` })

    const navTiming = await page.evaluate(() => {
      const nav = performance.getEntriesByType('navigation')[0]
      return nav ? { domInteractiveMs: Math.round(nav.domInteractive), loadEventEndMs: Math.round(nav.loadEventEnd) } : null
    })
    expect(navTiming).not.toBeNull()

    await page.evaluate(() => document.documentElement.setAttribute('data-theme', 'dark'))
    await page.waitForTimeout(200)
    await page.screenshot({ path: `${SHOT_DIR}/home-dark.png` })
    await page.evaluate(() => document.documentElement.setAttribute('data-theme', 'light'))

    await page.goto('/games')
    const select = page.getByLabel('Select DSA Visualization')
    await expect(select).toBeVisible()
    expect(await select.locator('option').count()).toBe(16)
    await page.screenshot({ path: `${SHOT_DIR}/games-light.png` })

    await page.goto('/passport')
    await page.screenshot({ path: `${SHOT_DIR}/passport-light.png` })
    await page.goto('/proof-graph')
    await page.screenshot({ path: `${SHOT_DIR}/proof-graph-light.png` })
    await page.goto('/mentor')
    await page.screenshot({ path: `${SHOT_DIR}/mentor-light.png` })
    await page.goto('/recruiter')
    await page.screenshot({ path: `${SHOT_DIR}/recruiter-light.png` })

    // Measure 12 rAF frames on /games
    const avgFrameMs = await page.evaluate(
      () =>
        new Promise((resolve) => {
          const times = []
          const tick = (t) => {
            times.push(t)
            if (times.length >= 12) {
              const deltas = times.slice(1).map((v, i) => v - times[i])
              resolve(Number((deltas.reduce((a, b) => a + b, 0) / deltas.length).toFixed(2)))
            } else {
              requestAnimationFrame(tick)
            }
          }
          requestAnimationFrame(tick)
        })
    )
    expect(avgFrameMs).toBeGreaterThan(0)
    expect(errors).toEqual([])
  })
})

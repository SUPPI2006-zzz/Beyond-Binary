import { test, expect } from '@playwright/test'

const BASELINE_DIR = 'C:/Users/supre/.gemini/antigravity/brain/e6e35497-16d3-468c-8390-513d00289adf/scratch/baseline'

test('Phase 6.5D Pre-Phase-7 visual, Solar System, dark/light & responsive baseline capture', async ({ page }) => {
  const pageErrors = []
  page.on('pageerror', (e) => pageErrors.push(e.message))

  // 1. Front page Solar System + Desktop Light & Dark
  await page.setViewportSize({ width: 1366, height: 800 })
  await page.goto('/')
  await expect(page.locator('canvas').first()).toBeVisible({ timeout: 10000 })
  await page.screenshot({ path: `${BASELINE_DIR}/home-desktop-light.png` })

  await page.evaluate(() => document.documentElement.setAttribute('data-theme', 'dark'))
  await page.waitForTimeout(250)
  await page.screenshot({ path: `${BASELINE_DIR}/home-desktop-dark.png` })
  await page.evaluate(() => document.documentElement.setAttribute('data-theme', 'light'))

  // 2. Core routes responsive overflow check (Desktop, Tablet, Mobile)
  const routes = ['/learner', '/journey', '/assess', '/interview', '/mentor', '/proof-graph', '/passport', '/recruiter', '/placement', '/games']
  for (const r of routes) {
    await page.setViewportSize({ width: 1366, height: 800 })
    await page.goto(r)
    await page.waitForTimeout(200)
    const overflowDesktop = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
    expect(overflowDesktop).toBeLessThanOrEqual(4)
  }

  await page.setViewportSize({ width: 768, height: 1024 })
  await page.goto('/proof-graph')
  await page.screenshot({ path: `${BASELINE_DIR}/proof-graph-tablet.png` })

  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/')
  await page.screenshot({ path: `${BASELINE_DIR}/home-mobile.png` })
  const overflowMobile = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
  expect(overflowMobile).toBeLessThanOrEqual(4)

  expect(pageErrors).toEqual([])
})

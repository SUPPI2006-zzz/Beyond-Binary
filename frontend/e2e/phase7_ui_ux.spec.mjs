import { test, expect } from '@playwright/test'

test.describe('Phase 7 Arctic Intelligence UI/UX Integration', () => {
  test('renders distributed animations across routes while preserving original Solar System in Dark & Light modes', async ({ page }) => {
    const errors = []
    page.on('pageerror', (e) => errors.push(e.message))

    // 1. Homepage: Solar System preserved + Manifesto + CardSwap + Chapters (Light & Dark)
    await page.setViewportSize({ width: 1366, height: 800 })
    await page.goto('/')
    await expect(page.locator('#skill-universe canvas').first()).toBeVisible({ timeout: 10000 })
    await expect(page.getByText('Arctic Proof Pillars')).toBeVisible()
    await expect(page.getByRole('button', { name: /Swap Next Card/i })).toBeVisible()

    await page.evaluate(() => document.documentElement.setAttribute('data-theme', 'dark'))
    await page.waitForTimeout(200)
    const overflowDesktop = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
    expect(overflowDesktop).toBeLessThanOrEqual(4)

    // 2. Passport: PrintedArtifactStage + ArcticCircularGallery
    await page.goto('/passport')
    await expect(page.getByText('Progressive Printed Artifact')).toBeVisible()
    await expect(page.getByText(/Curved Circular Gallery/i)).toBeVisible()

    // 3. Proof Graph: ExplodedProofAssembly
    await page.goto('/proof-graph')
    await expect(page.getByRole('button', { name: /Reassemble & Lock Stack/i })).toBeVisible()

    // 4. Games: TextPressure ("ARCTIC ARCADE")
    await page.goto('/games')
    await expect(page.getByLabel('ARCTIC ARCADE')).toBeVisible()

    // 5. Mobile viewport check (390px)
    await page.setViewportSize({ width: 390, height: 844 })
    await page.goto('/')
    await page.waitForTimeout(200)
    const overflowMobile = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
    expect(overflowMobile).toBeLessThanOrEqual(4)

    expect(errors).toEqual([])
  })
})

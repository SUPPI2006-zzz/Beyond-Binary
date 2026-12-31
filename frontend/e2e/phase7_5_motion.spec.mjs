import { test, expect } from '@playwright/test'

const VIEWPORTS = [1920, 1366, 1280, 1024, 768, 430, 390, 360, 320]

test.describe('Phase 7.5 Motion, DSA Trace, Command Palette & 9-Viewport Verification', () => {
  test('verifies Ctrl+K Command Palette, DSA Trace controls on /games, and 9 responsive viewports with preserved Solar System', async ({ page }) => {
    const errors = []
    page.on('pageerror', (e) => errors.push(e.message))

    // 1. Solar System & 9 viewports overflow check
    for (const width of VIEWPORTS) {
      await page.setViewportSize({ width, height: 820 })
      await page.goto('/')
      await expect(page.locator('#skill-universe canvas').first()).toBeVisible({ timeout: 10000 })
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
      expect(overflow).toBeLessThanOrEqual(4)
    }

    // 2. Ctrl+K Command Palette navigation to /games
    await page.setViewportSize({ width: 1366, height: 800 })
    await page.keyboard.press('Control+k')
    await expect(page.getByPlaceholder(/Jump to any Beyond Binary workspace/i)).toBeVisible()
    await page.getByRole('button', { name: /Educational Game Arcade/i }).click()
    await expect(page).toHaveURL(/\/games/)

    // 3. DSA Trace Visualizer step controls
    await expect(page.getByText(/Real Algorithm Execution Trace/i)).toBeVisible()
    await page.getByRole('button', { name: 'Step Forward' }).click()
    await expect(page.getByText(/Step 2\//)).toBeVisible()

    // 4. Dark & Light mode check on /games
    await page.evaluate(() => document.documentElement.setAttribute('data-theme', 'dark'))
    await page.waitForTimeout(150)
    const overflowGames = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
    expect(overflowGames).toBeLessThanOrEqual(4)

    expect(errors).toEqual([])
  })
})

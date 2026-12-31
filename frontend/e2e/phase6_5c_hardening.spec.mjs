import { test, expect } from '@playwright/test'

test.describe('Phase 6.5C Hardening E2E', () => {
  test('Proof Graph Extended Intelligence Suite loads and runs Digital Twin & Fairness Lab', async ({ page }) => {
    await page.goto('/proof-graph')
    await expect(page.getByText('Digital Twin, Transfer Map, Confidence & Fairness Lab')).toBeVisible()

    const twinBtn = page.getByRole('button', { name: 'Skill Digital Twin' })
    await expect(twinBtn).toBeVisible()
    await twinBtn.click()
    await expect(page.locator('pre')).toContainText('L050')

    const fairnessBtn = page.getByRole('button', { name: 'Fairness Evaluation Lab' })
    await fairnessBtn.click()
    await expect(page.locator('pre')).toContainText('{')
  })
})

import { devices, expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'

// Phone layout: every page fits the screen width, navigation works from the bottom tab bar and the menu,
// and the locality panel opens as a bottom sheet.
test.use({ ...devices['Pixel 7'] })

const PAGES = ['/', '/map', '/report', '/glossary', '/food-security', '/famine-risk', '/agriculture', '/markets',
  '/displacement', '/health-access', '/models', '/scenarios', '/optimization', '/data', '/methodology']
const SHOTS = process.env.THARA_SCREENSHOTS

async function settle(page: Page) {
  await page.waitForLoadState('networkidle')
  await expect(page.locator('.skeleton')).toHaveCount(0, { timeout: 45_000 })
  for (const m of await page.locator('.map-wrap').all()) await expect(m).toHaveAttribute('data-map-ready', '1')
}

test.describe('phone layout', () => {
  for (const path of PAGES) {
    test(`page ${path} fits the screen`, async ({ page }) => {
      const errors: string[] = []
      page.on('pageerror', (e) => errors.push(e.message))
      await page.goto(path)
      await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
      await settle(page)
      await expect(page.locator('.sidebar')).toBeHidden()
      await expect(page.locator('.tabbar')).toBeVisible()
      // no sideways scrolling of the page itself (wide tables scroll inside their cards)
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
      expect(overflow, `page is ${overflow}px wider than the screen`).toBeLessThanOrEqual(1)
      if (SHOTS) await page.screenshot({ path: `${SHOTS}/mobile${path === '/' ? '/overview' : path}.png`, fullPage: false })
      expect(errors, errors.join('\n')).toEqual([])
    })
  }

  test('tab bar and menu navigate between pages', async ({ page }) => {
    await page.goto('/')
    await page.locator('.tabbar').getByRole('link', { name: 'Report' }).click()
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Situation report')
    await page.locator('.tabbar').getByRole('button', { name: 'More' }).click()
    const menu = page.getByRole('dialog', { name: 'All pages' })
    await expect(menu).toBeVisible()
    await menu.getByRole('link', { name: 'Terminology' }).click()
    await expect(menu).toBeHidden()
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Terminology')
  })

  test('locality panel opens as a bottom sheet and closes', async ({ page }) => {
    await page.goto('/famine-risk')
    await expect(page.locator('table.data[aria-busy="true"]')).toHaveCount(0, { timeout: 60_000 })
    await expect(page.locator('table.data tbody tr').first()).not.toHaveText(/No rows|Loading/)
    await page.locator('table.data tbody tr').first().click()
    const sheet = page.locator('.region-panel')
    await expect(sheet).toBeVisible()
    const box = await sheet.boundingBox()
    const vp = page.viewportSize()!
    expect(box!.width).toBeGreaterThan(vp.width - 2)          // full width
    expect(box!.y + box!.height).toBeLessThanOrEqual(vp.height) // sits above the bottom edge
    await page.getByRole('button', { name: 'Close region panel' }).click()
    await expect(sheet).toBeHidden()
  })

  test('terminology search filters the table', async ({ page }) => {
    await page.goto('/glossary')
    await page.getByRole('searchbox', { name: 'Search terms' }).fill('MUAC')
    await expect(page.locator('#muac')).toBeVisible()
    const n = await page.locator('table.glossary tbody tr').count()
    expect(n).toBeGreaterThan(0)
    expect(n).toBeLessThan(10)
    await page.getByRole('searchbox', { name: 'Search terms' }).fill('')
    await expect(page.locator('table.glossary tbody tr')).toHaveCount(50)
  })

  test('report and menu work in Arabic, right to left', async ({ page }) => {
    await page.addInitScript(() => localStorage.setItem('thara-lang', 'ar'))
    await page.goto('/report')
    await expect(page.locator('html')).toHaveAttribute('dir', 'rtl')
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('تقرير الوضع')
    await expect(page.getByRole('heading', { name: 'الرسائل الرئيسية' })).toBeVisible()
    await page.locator('.tabbar').getByRole('button', { name: 'المزيد' }).click()
    await expect(page.getByRole('dialog', { name: 'كل الصفحات' })).toBeVisible()
    expect(await page.evaluate(() => [...(window.__tharaMissing ?? [])])).toEqual([])
  })
})

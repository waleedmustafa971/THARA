import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'

// Every page in Arabic: right-to-left layout, Arabic heading, no errors, and no interface string without an
// Arabic entry (lib/i18n records any miss in window.__tharaMissing).
const PAGES: [string, string][] = [
  ['/', 'نظرة عامة على الأمن الغذائي في السودان'],
  ['/map', 'خريطة السودان'],
  ['/food-security', 'الأمن الغذائي'],
  ['/famine-risk', 'الإنذار المبكر بمخاطر المجاعة'],
  ['/agriculture', 'الإجهاد الزراعي والبيئي'],
  ['/markets', 'أسواق الغذاء'],
  ['/displacement', 'النزوح والهشاشة'],
  ['/health-access', 'الصحة والوصول الإنساني'],
  ['/models', 'النماذج التنبؤية'],
  ['/scenarios', 'محاكي السيناريوهات'],
  ['/optimization', 'تحسين توزيع المساعدات'],
  ['/data', 'مرصد البيانات'],
  ['/methodology', 'البحث والمنهجية'],
  ['/report', 'تقرير الوضع'],
  ['/glossary', 'المصطلحات'],
]
const SHOTS = process.env.THARA_SCREENSHOTS

async function arabic(page: Page) {
  await page.addInitScript(() => localStorage.setItem('thara-lang', 'ar'))
}
const missing = (page: Page) => page.evaluate(() => [...(window.__tharaMissing ?? [])])

test.describe('Arabic interface', () => {
  for (const [path, heading] of PAGES) {
    test(`page ${path} in Arabic`, async ({ page }) => {
      await arabic(page)
      const errors: string[] = []
      page.on('pageerror', (e) => errors.push(e.message))
      page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()) })
      await page.goto(path)
      await expect(page.getByRole('heading', { level: 1 })).toHaveText(heading)
      await expect(page.locator('html')).toHaveAttribute('dir', 'rtl')
      await expect(page.locator('html')).toHaveAttribute('lang', 'ar')
      await page.waitForLoadState('networkidle')
      await expect(page.locator('.skeleton')).toHaveCount(0, { timeout: 45_000 })
      await expect(page.locator('table.data[aria-busy="true"]')).toHaveCount(0, { timeout: 45_000 })
      await expect(page.locator('.error')).toHaveCount(0)
      for (const m of await page.locator('.map-wrap').all()) await expect(m).toHaveAttribute('data-map-ready', '1')
      // the sidebar sits on the right in RTL
      const box = await page.locator('.sidebar').boundingBox()
      expect(box!.x).toBeGreaterThan(600)
      if (SHOTS) await page.screenshot({ path: `${SHOTS}/ar${path === '/' ? '/overview' : path}.png`, fullPage: true })
      expect(await missing(page)).toEqual([])
      expect(errors, errors.join('\n')).toEqual([])
    })
  }

  test('language switch toggles direction and persists', async ({ page }) => {
    await page.goto('/')
    await expect(page.locator('html')).toHaveAttribute('dir', 'ltr')
    await page.getByRole('button', { name: 'التبديل إلى العربية' }).click()
    await expect(page.locator('html')).toHaveAttribute('dir', 'rtl')
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('نظرة عامة على الأمن الغذائي في السودان')
    await page.reload()
    await expect(page.locator('html')).toHaveAttribute('dir', 'rtl')
    await page.getByRole('button', { name: 'Switch to English' }).click()
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Sudan food security overview')
  })

  test('place names come from the Arabic gazetteer', async ({ page }) => {
    await arabic(page)
    await page.goto('/famine-risk')
    await expect(page.locator('table.data[aria-busy="true"]')).toHaveCount(0, { timeout: 60_000 })
    await page.getByPlaceholder('تصفية…').fill('الفاشر')
    await expect(page.locator('table.data tbody tr').first()).toContainText('الفاشر')
    await page.locator('table.data tbody tr').first().click()
    // numbers inside Arabic text carry invisible direction isolates, so match the words around them
    await expect(page.getByText(/فأعلى عبر الزمن/)).toBeVisible()
    await expect(page.getByText('شمال دارفور').first()).toBeVisible()
    expect(await missing(page)).toEqual([])
  })

  test('famine disclaimer and model labels are translated', async ({ page }) => {
    await arabic(page)
    await page.goto('/famine-risk')
    await expect(page.getByText('لا يعلن THARA المجاعة ولا يصنّفها.')).toBeVisible()
    await expect(page.getByText('تقدير نموذجي').first()).toBeVisible()
  })

  test('every map layer renders in Arabic', async ({ page }) => {
    await arabic(page)
    await page.goto('/map')
    const select = page.getByLabel('طبقة الخريطة')
    await expect.poll(() => select.locator('option').count()).toBeGreaterThan(5)
    const ids = await select.locator('option').evaluateAll((os) => os.map((o) => (o as HTMLOptionElement).value))
    expect(ids.length).toBeGreaterThan(5)
    for (const id of ids) {
      await select.selectOption(id)
      await expect(page.locator('.map-wrap')).toHaveAttribute('data-map-ready', '1')
      await expect(page.getByText('لا توجد بيانات — وليست صفرًا')).toBeVisible()
    }
    await select.selectOption('lisa_change')
    await expect(page.getByText(/بعد تصحيح معدل الاكتشاف الكاذب/)).toBeVisible()
    expect(await missing(page)).toEqual([])
  })

  test('scenario and optimisation results in Arabic', async ({ page }) => {
    test.setTimeout(180_000)
    await arabic(page)
    await page.goto('/scenarios')
    await page.getByRole('button', { name: 'تصاعد النزاع' }).click()
    await page.getByRole('button', { name: 'تشغيل المحاكاة' }).click()
    await expect(page.getByText(/السكان الإضافيون في المرحلة/)).toBeVisible({ timeout: 150_000 })
    await expect(page.getByText('العلاقات المقدَّرة المستخدمة')).toBeVisible()
    await page.goto('/optimization')
    await page.getByRole('button', { name: 'حلّ', exact: true }).click()
    await expect(page.getByText('التوزيع حسب المحلية')).toBeVisible()
    expect(await missing(page)).toEqual([])
  })

  test('model and data tabs in Arabic', async ({ page }) => {
    await arabic(page)
    await page.goto('/models')
    await expect(page.locator('table.data[aria-busy="true"]')).toHaveCount(0, { timeout: 45_000 })
    await page.getByText('model_b_bayes_phase3plus').first().click()
    await expect(page.getByText('المقاييس (مجمَّعة عبر الطيّات، مرجَّحة بعدد الحالات)')).toBeVisible()
    await page.goto('/data')
    for (const tab of ['فحوص الجودة', 'تغطية المحليات', 'عمليات الإدخال', 'سجلّ التدقيق']) {
      await page.getByRole('radio', { name: tab }).click()
      await expect(page.locator('.skeleton')).toHaveCount(0, { timeout: 30_000 })
    }
    expect(await missing(page)).toEqual([])
  })
})

test('new cropland and nutrition views have Arabic text', async ({ page }) => {
  await arabic(page)
  await page.goto('/agriculture')
  await expect(page.getByText('إنتاج الذرة الرفيعة والدخن في الولايات')).toBeVisible()
  await page.getByRole('radio', { name: 'الغطاء النباتي في الأراضي الزراعية' }).click()
  await expect(page.locator('.map-wrap').first()).toHaveAttribute('data-map-ready', '1')
  await page.goto('/map')
  await page.getByLabel('طبقة الخريطة').selectOption('wasting_2018')
  await expect(page.getByText(/يبيّن أين كان الهزال مرتفعًا أصلًا/)).toBeVisible()
  await page.getByLabel('طبقة الخريطة').selectOption('crop_vegetation')
  await expect(page.locator('.map-wrap').first()).toHaveAttribute('data-map-ready', '1')
  await page.goto('/famine-risk')
  await expect(page.locator('table.data[aria-busy="true"]')).toHaveCount(0, { timeout: 60_000 })
  await expect(page.locator('table.data tbody tr').first()).not.toHaveText(/جارٍ/)
  await page.locator('table.data tbody tr').first().click()
  await expect(page.getByText('تغذية الأطفال')).toBeVisible()
  await page.waitForLoadState('networkidle')
  expect(await missing(page)).toEqual([])
})

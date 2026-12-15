import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'

const PAGES: [string, RegExp][] = [
  ['/', /Sudan food security overview/],
  ['/map', /Sudan map/],
  ['/food-security', /Food security/],
  ['/famine-risk', /Famine risk early warning/],
  ['/agriculture', /Agricultural & environmental stress/],
  ['/markets', /Food markets/],
  ['/displacement', /Displacement & vulnerability/],
  ['/health-access', /Health & humanitarian access/],
  ['/models', /Predictive models/],
  ['/scenarios', /Scenario simulator/],
  ['/optimization', /Aid allocation optimisation/],
  ['/data', /Data observatory/],
  ['/methodology', /Research & methodology/],
  ['/report', /Situation report/],
  ['/glossary', /Terminology/],
]

const SHOTS = process.env.THARA_SCREENSHOTS

function trackErrors(page: Page) {
  const errors: string[] = []
  page.on('pageerror', (e) => errors.push(`pageerror: ${e.message}`))
  page.on('console', (m) => { if (m.type() === 'error') errors.push(`console: ${m.text()}`) })
  page.on('response', (r) => { if (r.url().includes('/api/') && r.status() >= 400) errors.push(`HTTP ${r.status()} ${r.url()}`) })
  return errors
}

for (const theme of ['light', 'dark'] as const) {
  test.describe(`${theme} theme`, () => {
    for (const [path, heading] of PAGES) {
      test(`page ${path} renders without errors`, async ({ page }) => {
        await page.addInitScript((t) => localStorage.setItem('thara-theme', t), theme)
        const errors = trackErrors(page)
        await page.goto(path)
        await expect(page.getByRole('heading', { level: 1 })).toHaveText(heading)
        await page.waitForLoadState('networkidle')
        await expect(page.locator('.skeleton')).toHaveCount(0, { timeout: 45_000 })
        await expect(page.locator('table.data[aria-busy="true"]')).toHaveCount(0, { timeout: 45_000 })
        await expect(page.locator('.error')).toHaveCount(0)
        for (const m of await page.locator('.map-wrap').all()) await expect(m).toHaveAttribute('data-map-ready', '1')
        if (SHOTS) await page.screenshot({ path: `${SHOTS}/${theme}${path === '/' ? '/overview' : path}.png`, fullPage: true })
        expect(errors, errors.join('\n')).toEqual([])
      })
    }
  })
}

test('model outputs are never labelled as IPC classifications', async ({ page }) => {
  await page.goto('/famine-risk')
  await expect(page.getByText('THARA does not declare or classify famine.')).toBeVisible()
  await expect(page.getByText('Model estimate', { exact: false }).first()).toBeVisible()
})

test('map shows a no-data legend entry', async ({ page }) => {
  await page.goto('/map')
  await expect(page.getByText('No data — not zero')).toBeVisible()
})

test('region panel opens from the famine-risk table', async ({ page }) => {
  await page.goto('/famine-risk')
  await expect(page.locator('table.data[aria-busy="true"]')).toHaveCount(0, { timeout: 60_000 })
  await expect(page.locator('table.data tbody tr').first()).not.toHaveText(/No rows|Loading/)
  await page.locator('table.data tbody tr').first().click()
  await expect(page.getByText('IPC Phase 3+ share over time')).toBeVisible()
})

test('scenario simulation runs and labels output as hypothetical', async ({ page }) => {
  test.setTimeout(180_000)
  await page.goto('/scenarios')
  await page.getByRole('button', { name: 'Conflict escalation' }).click()
  await page.getByRole('button', { name: 'Run simulation' }).click()
  await expect(page.getByText('Additional people in Phase 3+ (median)')).toBeVisible({ timeout: 150_000 })
  await expect(page.getByText('Estimated relationships used')).toBeVisible()
})

test('optimisation solves with hypothetical assumptions', async ({ page }) => {
  await page.goto('/optimization')
  await page.getByRole('button', { name: 'Solve' }).click()
  await expect(page.getByText('Allocation by locality')).toBeVisible()
  await expect(page.getByText('Assumptions used (returned by the solver)')).toBeVisible()
})

test('theme toggle switches data-theme', async ({ page }) => {
  await page.goto('/')
  const before = await page.evaluate(() => document.documentElement.dataset.theme)
  await page.getByRole('button', { name: /Switch to/ }).click()
  const after = await page.evaluate(() => document.documentElement.dataset.theme)
  expect(after).not.toBe(before)
})

test('LISA layer reports multiple-testing correction', async ({ page }) => {
  await page.goto('/map')
  await page.getByLabel('Map layer').selectOption('lisa_change')
  await expect(page.getByText(/after FDR/).first()).toBeVisible({ timeout: 30_000 })
  await expect(page.getByText(/expected by chance/)).toBeVisible()
  await expect(page.locator('.map-wrap')).toHaveAttribute('data-map-ready', '1')
})

test('markets page shows reporting gaps and the composition-adjusted index', async ({ page }) => {
  await page.goto('/markets')
  await expect(page.getByText('Reporting gaps and selection bias')).toBeVisible({ timeout: 30_000 })
  await expect(page.getByText(/Composition-adjusted/).first()).toBeVisible()
  await expect(page.getByText('Local conflict during gaps')).toBeVisible()
})

test('agriculture page shows cropland layer, state production and the crop-mask comparison', async ({ page }) => {
  const errors = trackErrors(page)
  await page.goto('/agriculture')
  await expect(page.getByText('State production of sorghum and millet')).toBeVisible()
  await expect(page.getByText('Does the crop mask help? (Model D)')).toBeVisible()
  await expect(page.getByText('no detectable difference').first()).toBeVisible()
  await page.getByRole('radio', { name: 'Cropland vegetation' }).click()
  await expect(page.getByText('Cropland vegetation, season FPAR anomaly (z)')).toBeVisible()
  await expect(page.locator('.map-wrap').first()).toHaveAttribute('data-map-ready', '1')
  expect(errors, errors.join('\n')).toEqual([])
})

test('2018 wasting layer is labelled as a pre-war baseline', async ({ page }) => {
  await page.goto('/map')
  await page.getByLabel('Map layer').selectOption('wasting_2018')
  await expect(page.getByText(/Measured in 2018, before the April 2023 war/)).toBeVisible()
  await expect(page.getByText('≥ 15% (very high)')).toBeVisible()
})

test('region panel shows child nutrition with its caveats', async ({ page }) => {
  await page.goto('/famine-risk')
  await expect(page.locator('table.data[aria-busy="true"]')).toHaveCount(0, { timeout: 60_000 })
  await expect(page.locator('table.data tbody tr').first()).not.toHaveText(/No rows|Loading/)
  await page.locator('table.data tbody tr').first().click()
  await expect(page.getByText('Child nutrition')).toBeVisible()
  await expect(page.getByText(/planning caseloads \(estimates, not survey results/)).toBeVisible()
})

test('documented-incidents layer and locality card say they are not a measure of all violence', async ({ page }) => {
  await page.goto('/map')
  await page.getByLabel('Map layer').selectOption('verified_incidents')
  await expect(page.getByText(/Grey means no documented incident, not no violence/)).toBeVisible()
  await expect(page.getByText('Documented incidents, last 12 months')).toBeVisible()
  await expect(page.getByText(/^Period \d{4}-\d{2} – \d{4}-\d{2}$/)).toBeVisible()
  // open the locality with the most documented incidents from the famine-risk table
  const layer = await (await page.request.get('http://localhost:8000/api/v1/map/layer/verified_incidents')).json()
  const top = [...layer.values].sort((a: { value: number }, b: { value: number }) => b.value - a.value)[0].geo_id
  const name = (await (await page.request.get(`http://localhost:8000/api/v1/regions/${top}`)).json()).unit.name_en
  await page.goto('/famine-risk')
  await expect(page.locator('table.data[aria-busy="true"]')).toHaveCount(0, { timeout: 60_000 })
  await page.locator('table.data tbody tr', { hasText: name }).first().click()
  const card = page.locator('.card', { hasText: 'Documented incidents' })
  await expect(card).toBeVisible()
  await expect(card.getByText(/ACLED events are excluded here/)).toBeVisible()
  await card.screenshot({ path: 'test-results/incidents-card.png' })
})

test('health and access page shows warning signals, not forecasts, and opens a locality profile', async ({ page }) => {
  const errors = trackErrors(page)
  await page.goto('/health-access')
  await expect(page.getByText(/These are warning signals, not forecasts/)).toBeVisible()
  await expect(page.locator('table.data[aria-busy="true"]')).toHaveCount(0, { timeout: 60_000 })
  for (const name of ['Organisations reporting', 'Hospital within 1 hour', 'Warning signals']) {
    await page.getByRole('radio', { name }).click()
    await expect(page.locator('.map-legend, .legend').first()).toBeVisible()
  }
  await page.locator('table.data tbody tr').first().click()
  const card = page.locator('.card', { hasText: 'Health and humanitarian access' }).filter({ hasText: 'Watch level' })
  await expect(card).toBeVisible()
  await card.screenshot({ path: 'test-results/access-card.png' })
  expect(errors).toEqual([])
})

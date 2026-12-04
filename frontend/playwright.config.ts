import { defineConfig, devices } from '@playwright/test'

// Smoke tests against a running stack: API on :8000, Vite dev server on :5173.
// Start them with `uvicorn thara.api.main:app --port 8000` and `npm run dev`, or let
// Playwright start the frontend (webServer) when THARA_E2E_START=1.
export default defineConfig({
  testDir: './e2e',
  timeout: 90_000,
  expect: { timeout: 30_000 },
  fullyParallel: false,
  workers: 1,
  reporter: [['list']],
  use: {
    baseURL: process.env.THARA_BASE_URL ?? 'http://localhost:5173',
    viewport: { width: 1440, height: 1000 },
    trace: 'retain-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 1000 } } }],
  webServer: process.env.THARA_E2E_START
    ? { command: 'npm run dev -- --port 5173 --strictPort', url: 'http://localhost:5173', reuseExistingServer: true, timeout: 60_000 }
    : undefined,
})

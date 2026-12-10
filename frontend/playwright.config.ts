import { defineConfig, devices } from '@playwright/test'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import e2eDate from './e2e/support/e2e-date.json' with { type: 'json' }

const frontendDir = dirname(fileURLToPath(import.meta.url))
const repoRoot = resolve(frontendDir, '..')
const backendDir = join(repoRoot, 'backend')
const e2eRoot = join(backendDir, '.e2e')
const baseURL = 'http://127.0.0.1:5173'

const e2eEnv = {
  ...process.env,
  DJANGO_SETTINGS_MODULE: 'config.e2e',
  BAMBOO_E2E_ROOT: e2eRoot,
  BAMBOO_E2E_DB: join(e2eRoot, 'db.sqlite3'),
  BAMBOO_E2E_MEDIA_ROOT: join(e2eRoot, 'media'),
  BAMBOO_E2E_TODAY: e2eDate.today,
}

export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  workers: 1,
  retries: 0,
  timeout: 60_000,
  expect: { timeout: 10_000 },
  outputDir: 'test-results',
  reporter: [
    ['list'],
    ['html', { open: 'never', outputFolder: 'playwright-report' }],
  ],
  use: {
    baseURL,
    locale: 'en-CA',
    timezoneId: 'America/Toronto',
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
    viewport: { width: 1280, height: 900 },
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],
  webServer: [
    {
      command:
        '.venv/bin/python manage.py runserver 127.0.0.1:8000 --settings=config.e2e --noreload',
      cwd: backendDir,
      url: 'http://127.0.0.1:8000/api/health/',
      env: e2eEnv,
      reuseExistingServer: false,
      timeout: 120_000,
    },
    {
      command: 'npm run dev -- --host 127.0.0.1 --port 5173 --strictPort',
      cwd: frontendDir,
      url: baseURL,
      reuseExistingServer: false,
      timeout: 120_000,
    },
  ],
})

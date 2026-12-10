import type { Page } from '@playwright/test'
import { FIXED_NOW } from './constants'

/**
 * Freeze the browser calendar at the fixed challenge date without pausing
 * timers, so React effects and request timeouts continue to work.
 *
 * The CSRF cookie is warmed first. The Vite dev server runs React StrictMode,
 * which double-invokes effects; without an existing cookie, two concurrent
 * CSRF bootstrap requests can race and rotate the secret, producing a spurious
 * 403 on the first mutation. A normal returning browser already has the cookie.
 */
export async function freezeBrowserClock(page: Page): Promise<void> {
  await page.clock.install({ time: FIXED_NOW })
  await page.clock.setFixedTime(FIXED_NOW)
  await page.request.get('/api/users/auth/csrf/')
}

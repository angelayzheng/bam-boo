import { expect, test } from '@playwright/test'
import { freezeBrowserClock } from '../support/clock'

test.describe('recoverable error states', () => {
  test('recovers the home page after the challenge summaries fail', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    let offline = true
    await page.route('**/api/challenges/', (route) =>
      offline ? route.abort() : route.continue(),
    )

    await page.goto('/')
    await expect(
      page.getByRole('button', { name: 'Retry connection' }),
    ).toBeVisible()

    offline = false
    await page.getByRole('button', { name: 'Retry connection' }).click()
    await expect(
      page.getByRole('heading', { level: 1, name: 'Forgot Password x3' }),
    ).toBeVisible()
  })

  test('recovers the home page after the session check fails', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    let offline = true
    await page.route('**/api/users/auth/me/', (route) =>
      offline ? route.abort() : route.continue(),
    )

    await page.goto('/')
    await expect(
      page.getByText(
        'Account services are unavailable. Make sure the Django backend is running.',
      ),
    ).toBeVisible()

    offline = false
    await page.getByRole('button', { name: 'Retry connection' }).click()
    await expect(
      page.getByRole('heading', { level: 1, name: 'Forgot Password x3' }),
    ).toBeVisible()
  })
})

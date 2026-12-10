import { expect, test } from '@playwright/test'
import { ChallengePage } from '../support/pages/challenge.page'
import { ChallengesPage } from '../support/pages/challenges.page'
import { freezeBrowserClock } from '../support/clock'
import { CHALLENGES } from '../support/constants'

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

  test('retries a failed challenge load', async ({ page }) => {
    await freezeBrowserClock(page)
    let offline = true
    await page.route('**/api/challenges/*/attempts/', (route) =>
      offline ? route.abort() : route.continue(),
    )

    const challenge = new ChallengePage(page)
    await challenge.goto(CHALLENGES.forgot)
    await expect(
      page.getByRole('button', { name: 'Retry loading' }),
    ).toBeVisible()

    offline = false
    await page.getByRole('button', { name: 'Retry loading' }).click()
    await challenge.expectToneStage()
  })

  test('retries a failed challenge search', async ({ page }) => {
    await freezeBrowserClock(page)
    let offline = true
    await page.route(/\/api\/challenges\/(\?.*)?$/, (route) =>
      offline ? route.abort() : route.continue(),
    )

    const challenges = new ChallengesPage(page)
    await challenges.goto()
    await expect(
      page.getByRole('button', { name: 'Retry search' }),
    ).toBeVisible()

    offline = false
    await page.getByRole('button', { name: 'Retry search' }).click()
    await expect(challenges.card('Forgot Password x3')).toBeVisible()
  })
})

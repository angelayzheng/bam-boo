import { expect, test } from '@playwright/test'
import { ChallengePage } from '../support/pages/challenge.page'
import { ResultsPage } from '../support/pages/results.page'
import { freezeBrowserClock } from '../support/clock'
import { CHALLENGES } from '../support/constants'

test.describe('retained results', () => {
  test('reports an unavailable result when nothing was retained', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    await page.goto(`/challenges/${CHALLENGES.forgot}/complete`)

    await expect(page.getByRole('alert')).toContainText(
      'This result is no longer available.',
    )
    await page.getByRole('button', { name: 'Back to calendar' }).click()
    await expect(
      page.getByRole('heading', { level: 1, name: 'Forgot Password x3' }),
    ).toBeVisible()
  })

  test('restores a completed result after a reload', async ({ page }) => {
    await freezeBrowserClock(page)
    const challenge = new ChallengePage(page)
    await challenge.goto(CHALLENGES.forgot)
    await challenge.completeCorrectly()

    const results = new ResultsPage(page)
    await results.expectComplete()

    await page.reload()
    await results.expectComplete()
    await expect(results.status(/kept in this browser session/)).toBeVisible()
  })

  test('does not show a retained result under a different slug', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    const challenge = new ChallengePage(page)
    await challenge.goto(CHALLENGES.forgot)
    await challenge.completeCorrectly()

    await page.goto(`/challenges/${CHALLENGES.charged}/complete`)
    await expect(page.getByRole('alert')).toContainText(
      'This result is no longer available.',
    )
  })

  test('offers a retry that starts the challenge again', async ({ page }) => {
    await freezeBrowserClock(page)
    const challenge = new ChallengePage(page)
    await challenge.goto(CHALLENGES.forgot)
    await challenge.completeCorrectly()

    const results = new ResultsPage(page)
    await results.expectComplete()
    await results.retryChallenge().click()

    await expect(page).toHaveURL(/\/challenges\/forgot-password-x3$/)
    await challenge.expectToneStage()
  })
})

import { expect, test } from '@playwright/test'
import { ChallengePage } from '../support/pages/challenge.page'
import { HomePage } from '../support/pages/home.page'
import { freezeBrowserClock } from '../support/clock'
import { CHALLENGES } from '../support/constants'

test.describe('starting and resuming a challenge', () => {
  test('starts today’s challenge from the home page', async ({ page }) => {
    await freezeBrowserClock(page)
    const home = new HomePage(page)
    await home.goto()
    await home.expectLoaded()
    await home.start()

    await expect(page).toHaveURL(/\/challenges\/forgot-password-x3$/)
    await new ChallengePage(page).expectToneStage()
  })

  test('restarts a tone-stage attempt when the page reloads before grading', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    const challenge = new ChallengePage(page)
    await challenge.goto(CHALLENGES.forgot)
    await challenge.expectToneStage()

    await page.reload()
    await challenge.expectToneStage()
    await expect(page.getByText(/Tone accepted:/)).toHaveCount(0)

    await challenge.submitTone('frustrated')
    await challenge.expectConversation()
  })

  test('resumes a graded conversation after a reload', async ({ page }) => {
    await freezeBrowserClock(page)
    const challenge = new ChallengePage(page)
    await challenge.goto(CHALLENGES.forgot)
    await challenge.expectToneStage()
    await challenge.submitTone('frustrated')
    await challenge.expectConversation()

    await page.reload()
    await challenge.expectConversation()
    await expect(page.getByText('Your conversation')).toBeVisible()
  })

  test('starts a fresh run after a completed attempt', async ({ page }) => {
    await freezeBrowserClock(page)
    const challenge = new ChallengePage(page)
    await challenge.goto(CHALLENGES.forgot)
    await challenge.completeCorrectly()

    await challenge.goto(CHALLENGES.forgot)
    await challenge.expectToneStage()
    await expect(page.getByText(/Tone accepted:/)).toHaveCount(0)
  })
})

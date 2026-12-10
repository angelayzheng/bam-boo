import { expect, test } from '@playwright/test'
import { AuthPage } from '../support/pages/auth.page'
import { ChallengePage } from '../support/pages/challenge.page'
import { ProfilePage } from '../support/pages/profile.page'
import { ResultsPage } from '../support/pages/results.page'
import { freezeBrowserClock } from '../support/clock'
import { CHALLENGES, PASSWORD, USERS } from '../support/constants'

test.describe('signed-in completion', () => {
  test('saves a completed challenge automatically', async ({ page }) => {
    await freezeBrowserClock(page)
    await new AuthPage(page).login(USERS.signed, PASSWORD)

    const challenge = new ChallengePage(page)
    await challenge.goto(CHALLENGES.forgot)
    await challenge.completeCorrectly()

    const results = new ResultsPage(page)
    await results.expectComplete()
    await expect(results.status(/Score saved to your profile/)).toBeVisible()

    await results.viewProfile().click()
    const profile = new ProfilePage(page)
    await profile.expectLoaded(USERS.signed)
    await expect(profile.stat('Completed challenges')).toHaveText('1')
    await expect(profile.stat('Total score')).toContainText(/[1-3]/)
    await expect(profile.scoreTable()).toContainText('Forgot Password x3')
  })
})

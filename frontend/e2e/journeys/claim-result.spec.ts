import { expect, test } from '@playwright/test'
import { AuthPage } from '../support/pages/auth.page'
import { ChallengePage } from '../support/pages/challenge.page'
import { ProfilePage } from '../support/pages/profile.page'
import { ResultsPage } from '../support/pages/results.page'
import { freezeBrowserClock } from '../support/clock'
import {
  CHALLENGES,
  PASSWORD,
  USERS,
  uniqueUsername,
} from '../support/constants'

test.describe('claiming a completed result', () => {
  test('a guest can create an account and save the pending result', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    const challenge = new ChallengePage(page)
    await challenge.goto(CHALLENGES.forgot)
    await challenge.completeCorrectly()

    const results = new ResultsPage(page)
    await results.expectComplete()
    await results.loginToSave().click()
    await expect(page).toHaveURL(/\/login$/)

    await page.getByRole('link', { name: 'Create an account' }).click()
    await expect(page).toHaveURL(/\/signup$/)

    const username = uniqueUsername('claim')
    const auth = new AuthPage(page)
    await page.locator('#username').fill(username)
    await page.locator('#password').fill(PASSWORD)
    await page.locator('#confirmation').fill(PASSWORD)
    await auth.submitButton().click()

    await expect(page).toHaveURL(/\/complete$/)
    await expect(results.status(/Score saved to your profile/)).toBeVisible()

    await results.viewProfile().click()
    const profile = new ProfilePage(page)
    await profile.expectLoaded(username)
    await expect(profile.stat('Completed challenges')).toHaveText('1')
    await expect(profile.stat('Total score')).toContainText(/\d+/)
    await expect(profile.scoreTable()).toContainText('Forgot Password x3')
  })

  test('a signed-in learner has their completion saved automatically', async ({
    page,
  }) => {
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

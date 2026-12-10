import { expect, test, type Page } from '@playwright/test'
import { AuthPage } from '../support/pages/auth.page'
import { ChallengePage } from '../support/pages/challenge.page'
import { HomePage } from '../support/pages/home.page'
import { ProfilePage } from '../support/pages/profile.page'
import { ResultsPage } from '../support/pages/results.page'
import { freezeBrowserClock } from '../support/clock'
import { CHALLENGES, PASSWORD, uniqueUsername } from '../support/constants'

const ATTEMPT_KEY = `bam-boo:challenge-attempt:${CHALLENGES.forgot}`

async function readAttemptId(page: Page) {
  return page.evaluate(
    (key: string) => window.sessionStorage.getItem(key),
    ATTEMPT_KEY,
  )
}

test.describe('guest challenge journey', () => {
  test('starts, resumes, reloads the result, and claims it by signing up', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    const home = new HomePage(page)
    await home.goto()
    await home.expectLoaded()
    await home.start()

    const challenge = new ChallengePage(page)
    await expect(page).toHaveURL(/\/challenges\/forgot-password-x3$/)
    await challenge.expectToneStage()
    const firstAttempt = await readAttemptId(page)
    expect(firstAttempt).toBeTruthy()

    // An ungraded tone-stage attempt restarts when the page reloads.
    await page.reload()
    await challenge.expectToneStage()
    await expect(page.getByText(/Tone accepted:/)).toHaveCount(0)
    const restartedAttempt = await readAttemptId(page)
    expect(restartedAttempt).toBeTruthy()
    expect(restartedAttempt).not.toBe(firstAttempt)

    await challenge.submitTone('frustrated')
    await challenge.expectConversation()
    const gradedAttempt = await readAttemptId(page)
    expect(gradedAttempt).toBe(restartedAttempt)

    // A graded conversation resumes from the same stored attempt.
    await page.reload()
    await challenge.expectConversation()
    await expect(page.getByText('Your conversation')).toBeVisible()
    expect(await readAttemptId(page)).toBe(gradedAttempt)

    await challenge.finishConversation()
    await challenge.submitAction('reset password')

    const results = new ResultsPage(page)
    await results.expectComplete()
    await expect(results.status(/kept in this browser session/)).toBeVisible()

    // The completed result is retained in browser storage.
    await page.reload()
    await results.expectComplete()
    await expect(results.status(/kept in this browser session/)).toBeVisible()

    await results.loginToSave().click()
    await expect(page).toHaveURL(/\/login$/)
    await page.getByRole('link', { name: 'Create an account' }).click()
    await expect(page).toHaveURL(/\/signup$/)

    const username = uniqueUsername('journey')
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
    await expect(profile.stat('Total score')).toContainText(/[1-3]/)
    await expect(profile.scoreTable()).toContainText('Forgot Password x3')

    // The saved attempt uses the pinned test date, so the calendar marks
    // today's demo tile complete and the new account's streak is one day.
    await page.getByRole('button', { name: 'Back to recordings' }).click()
    await home.expectLoaded()
    await expect(page.getByText('1-day streak')).toBeVisible()
    await expect(home.day(/Replay Forgot Password x3/)).toBeVisible()
  })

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
})

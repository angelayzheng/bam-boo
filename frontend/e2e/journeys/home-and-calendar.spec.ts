import { expect, test } from '@playwright/test'
import { AuthPage } from '../support/pages/auth.page'
import { HomePage } from '../support/pages/home.page'
import { freezeBrowserClock } from '../support/clock'
import { PASSWORD, USERS } from '../support/constants'

test.describe('home and calendar', () => {
  test('a guest sees the daily challenge, December calendar, and leaderboard', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    const home = new HomePage(page)
    await home.goto()

    await home.expectLoaded()
    await expect(page.getByText('Thursday, December 3, 2026')).toBeVisible()
    await expect(home.startButton()).toBeVisible()
    await expect(home.monthHeading('December 2026')).toBeVisible()

    await expect(home.day(/Charged Twice/)).toBeVisible()
    await expect(home.day(/Forgot Password x3/)).toBeVisible()

    await expect(home.leaderboardRow('e2e-high')).toContainText('100pts')
    await expect(home.leaderboardRow('e2e-player')).toContainText('99pts')
  })

  test('month navigation moves between adjacent calendar months', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    const home = new HomePage(page)
    await home.goto()
    await expect(home.monthHeading('December 2026')).toBeVisible()

    await home.previousMonth().click()
    await expect(home.monthHeading('November 2026')).toBeVisible()

    await home.nextMonth().click()
    await expect(home.monthHeading('December 2026')).toBeVisible()
  })

  test('a signed-in learner sees completed days and their streak', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    const auth = new AuthPage(page)
    await auth.login(USERS.completed, PASSWORD)

    const home = new HomePage(page)
    await home.goto()
    await home.expectLoaded()
    await expect(page.getByText('3-day streak')).toBeVisible()
    await expect(home.day(/Replay Charged Twice, 2 of 3 stars/)).toBeVisible()
  })

  test('the leaderboard card links to the full leaderboard', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    const home = new HomePage(page)
    await home.goto()
    await home.expectLoaded()

    await page.getByRole('link', { name: 'View Full Leaderboard' }).click()
    await expect(page).toHaveURL(/\/leaderboard$/)
    await expect(
      page.getByRole('heading', { level: 1, name: 'Leaderboard' }),
    ).toBeVisible()
  })
})

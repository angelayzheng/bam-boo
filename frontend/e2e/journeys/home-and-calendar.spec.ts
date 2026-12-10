import { expect, test } from '@playwright/test'
import { AuthPage } from '../support/pages/auth.page'
import { HomePage } from '../support/pages/home.page'
import { freezeBrowserClock } from '../support/clock'
import {
  MONTH_LABEL,
  PASSWORD,
  PREVIOUS_MONTH_LABEL,
  TODAY_LABEL,
  USERS,
} from '../support/constants'

test.describe('home and calendar', () => {
  test('a guest sees the daily challenge, calendar, and leaderboard', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    const home = new HomePage(page)
    await home.goto()

    await home.expectLoaded()
    await expect(page.getByText(TODAY_LABEL)).toBeVisible()
    await expect(home.startButton()).toBeVisible()
    await expect(home.monthHeading(MONTH_LABEL)).toBeVisible()

    await expect(home.day(/Charged Twice/)).toBeVisible()
    await expect(home.day(/Forgot Password x3/)).toBeVisible()

    await expect(home.leaderboardRow('e2e-high')).toContainText('100pts')
    await expect(home.leaderboardRow('e2e-player')).toContainText('99pts')

    await page.getByRole('link', { name: 'View Full Leaderboard' }).click()
    await expect(page).toHaveURL(/\/leaderboard$/)
    await expect(
      page.getByRole('heading', { level: 1, name: 'Leaderboard' }),
    ).toBeVisible()
  })

  test('month navigation moves between adjacent calendar months', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    const home = new HomePage(page)
    await home.goto()
    await expect(home.monthHeading(MONTH_LABEL)).toBeVisible()

    await home.previousMonth().click()
    await expect(home.monthHeading(PREVIOUS_MONTH_LABEL)).toBeVisible()

    await home.nextMonth().click()
    await expect(home.monthHeading(MONTH_LABEL)).toBeVisible()
  })

  test('a signed-in learner sees completed days and their streak', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    await new AuthPage(page).login(USERS.completed, PASSWORD)

    const home = new HomePage(page)
    await home.goto()
    await home.expectLoaded()
    await expect(page.getByText('3-day streak')).toBeVisible()
    await expect(home.day(/Replay Charged Twice, 2 of 3 stars/)).toBeVisible()
  })
})

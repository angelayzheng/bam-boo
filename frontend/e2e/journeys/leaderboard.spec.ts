import { expect, test } from '@playwright/test'
import { AuthPage } from '../support/pages/auth.page'
import { LeaderboardPage } from '../support/pages/leaderboard.page'
import { freezeBrowserClock } from '../support/clock'
import { PASSWORD, USERS } from '../support/constants'

test.describe('leaderboard', () => {
  test('shows the top ten in score order with deterministic ties', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    const leaderboard = new LeaderboardPage(page)
    await leaderboard.goto()

    await expect(leaderboard.rows()).toHaveCount(10)
    await expect(leaderboard.row(USERS.admin)).toHaveCount(0)
    await expect(leaderboard.row('e2e-high')).toContainText('100pts')
    await expect(leaderboard.row('e2e-player')).toContainText('99pts')

    await expect(leaderboard.row('e2e-rival-01')).toHaveCount(1)
    await expect(leaderboard.row('e2e-rival-08')).toHaveCount(1)
    await expect(leaderboard.row('e2e-rival-09')).toHaveCount(0)
    await expect(leaderboard.row('e2e-rival-12')).toHaveCount(0)
  })

  test('highlights the signed-in learner', async ({ page }) => {
    await freezeBrowserClock(page)
    await new AuthPage(page).login(USERS.player, PASSWORD)

    const leaderboard = new LeaderboardPage(page)
    await leaderboard.goto()
    await expect(leaderboard.row('e2e-player')).toContainText('(you)')
  })

  test('shows an empty state when there are no rankings', async ({ page }) => {
    await freezeBrowserClock(page)
    await page.route('**/api/users/leaderboard/', (route) =>
      route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ leaderboard: [] }),
      }),
    )

    const leaderboard = new LeaderboardPage(page)
    await leaderboard.goto()
    await expect(
      page.getByText('No rankings yet. Complete a challenge to get started.'),
    ).toBeVisible()
  })

  test('retries after a leaderboard failure', async ({ page }) => {
    await freezeBrowserClock(page)
    let offline = true
    await page.route('**/api/users/leaderboard/', (route) =>
      offline ? route.abort() : route.continue(),
    )

    const leaderboard = new LeaderboardPage(page)
    await leaderboard.goto()
    await expect(leaderboard.retry()).toBeVisible()

    offline = false
    await leaderboard.retry().click()
    await expect(leaderboard.row('e2e-high')).toBeVisible()
  })
})

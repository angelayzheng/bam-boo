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

    const rows = leaderboard.rows()
    await expect(rows).toHaveCount(10)
    await expect(leaderboard.row(USERS.admin)).toHaveCount(0)

    await expect(rows.nth(0)).toContainText('e2e-high')
    await expect(rows.nth(0)).toContainText('100pts')
    await expect(rows.nth(1)).toContainText('e2e-player')
    await expect(rows.nth(1)).toContainText('99pts')
    for (let index = 0; index < 8; index += 1) {
      const rival = String(index + 1).padStart(2, '0')
      const row = rows.nth(index + 2)
      await expect(row).toContainText(`e2e-rival-${rival}`)
      await expect(row).toContainText('50pts')
    }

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

  test('shows an empty state and retries after a leaderboard failure', async ({
    page,
  }) => {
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

    await page.unroute('**/api/users/leaderboard/')
    let offline = true
    await page.route('**/api/users/leaderboard/', (route) =>
      offline ? route.abort() : route.continue(),
    )
    await page.reload()
    await expect(leaderboard.retry()).toBeVisible()

    offline = false
    await page.unroute('**/api/users/leaderboard/')
    await leaderboard.retry().click()
    await expect(leaderboard.row('e2e-high')).toBeVisible()
  })
})

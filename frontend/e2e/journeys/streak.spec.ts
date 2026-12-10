import { expect, test } from '@playwright/test'
import { AuthPage } from '../support/pages/auth.page'
import { HomePage } from '../support/pages/home.page'
import { freezeBrowserClock } from '../support/clock'
import { PASSWORD, USERS } from '../support/constants'

test.describe('challenge streak', () => {
  test('counts consecutive challenge days through today', async ({ page }) => {
    await freezeBrowserClock(page)
    await new AuthPage(page).login(USERS.completed, PASSWORD)
    const home = new HomePage(page)
    await home.goto()
    await home.expectLoaded()

    await expect(page.getByText('3-day streak')).toBeVisible()
  })

  test('resets the streak when yesterday is missing', async ({ page }) => {
    await freezeBrowserClock(page)
    await new AuthPage(page).login(USERS.gap, PASSWORD)
    const home = new HomePage(page)
    await home.goto()
    await home.expectLoaded()

    await expect(page.getByText('1-day streak')).toBeVisible()
  })

  test('shows no streak for a learner without challenge days', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    await new AuthPage(page).login(USERS.avatar, PASSWORD)
    const home = new HomePage(page)
    await home.goto()
    await home.expectLoaded()

    await expect(page.getByText('0-day streak')).toBeVisible()
  })
})

import { expect, test } from '@playwright/test'
import { AuthPage } from '../support/pages/auth.page'
import { HomePage } from '../support/pages/home.page'
import { freezeBrowserClock } from '../support/clock'
import { PASSWORD, USERS } from '../support/constants'

test.describe('navigation', () => {
  test('header links navigate between the main pages', async ({ page }) => {
    await freezeBrowserClock(page)
    const home = new HomePage(page)
    await home.goto()
    await home.expectLoaded()

    const allChallenges = page.getByRole('link', { name: 'All Challenges' })
    await allChallenges.click()
    await expect(page).toHaveURL(/\/challenges$/)
    await expect(allChallenges).toHaveAttribute('aria-current', 'page')

    const leaderboard = page.getByRole('link', { name: 'Leaderboard' })
    await leaderboard.click()
    await expect(page).toHaveURL(/\/leaderboard$/)
    await expect(leaderboard).toHaveAttribute('aria-current', 'page')

    await page.getByRole('link', { name: 'Today’s Challenge' }).click()
    await expect(page).toHaveURL(/\/challenges\/[A-Za-z0-9_-]+$/)
    await expect(page.getByText('Opening statement')).toBeVisible()
  })

  test('supports browser back and forward navigation', async ({ page }) => {
    await freezeBrowserClock(page)
    const home = new HomePage(page)
    await home.goto()
    await home.expectLoaded()

    await page.getByRole('link', { name: 'All Challenges' }).click()
    await expect(page).toHaveURL(/\/challenges$/)

    await page.goBack()
    await expect(page).toHaveURL(/\/$/)
    await home.expectLoaded()

    await page.goForward()
    await expect(page).toHaveURL(/\/challenges$/)
  })

  test('routes the account link by session state', async ({ page }) => {
    await freezeBrowserClock(page)
    const home = new HomePage(page)
    await home.goto()
    await home.expectLoaded()

    await page.getByRole('link', { name: 'Log in' }).click()
    await expect(page).toHaveURL(/\/login$/)

    await new AuthPage(page).login(USERS.avatar, PASSWORD)
    await home.goto()
    await home.expectLoaded()
    await page.getByRole('link', { name: USERS.avatar }).click()
    await expect(page).toHaveURL(/\/profile$/)
  })

  test('accepts trailing slashes on static routes', async ({ page }) => {
    await freezeBrowserClock(page)
    await page.goto('/challenges/')
    await expect(
      page.getByRole('heading', { name: 'All Challenges' }),
    ).toBeVisible()

    await page.goto('/leaderboard/')
    await expect(
      page.getByRole('heading', { level: 1, name: 'Leaderboard' }),
    ).toBeVisible()
  })
})

import { expect, test } from '@playwright/test'
import { AuthPage } from '../support/pages/auth.page'
import { ProfilePage } from '../support/pages/profile.page'
import { freezeBrowserClock } from '../support/clock'
import { PASSWORD, USERS } from '../support/constants'

test.describe('log in and log out', () => {
  test('logs in, restores the session on reload, and logs out', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    const auth = new AuthPage(page)
    await auth.login(USERS.player, PASSWORD)

    const profile = new ProfilePage(page)
    await profile.expectLoaded(USERS.player)

    await page.reload()
    await profile.expectLoaded(USERS.player)

    await profile.logout()
    await expect(
      page.getByRole('heading', { name: 'Welcome back' }),
    ).toBeVisible()
  })

  test('rejects invalid credentials and inactive accounts', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    const auth = new AuthPage(page)
    await auth.gotoLogin()
    await page.locator('#username').fill(USERS.player)
    await page.locator('#password').fill('wrong-password')
    await auth.submitButton().click()
    await expect(auth.error()).toBeVisible()
    await expect(page).toHaveURL(/\/login$/)

    await auth.gotoLogin()
    await page.locator('#username').fill(USERS.inactive)
    await page.locator('#password').fill(PASSWORD)
    await auth.submitButton().click()
    await expect(auth.error()).toBeVisible()
    await expect(page).toHaveURL(/\/login$/)
  })

  test('requires a session to open the profile', async ({ page }) => {
    await freezeBrowserClock(page)
    await page.goto('/profile')

    await expect(
      page.getByRole('heading', { name: 'Welcome back' }),
    ).toBeVisible()
  })

  test('treats an expired session as signed out', async ({ page, context }) => {
    await freezeBrowserClock(page)
    await new AuthPage(page).login(USERS.avatar, PASSWORD)

    await context.clearCookies()
    await page.goto('/profile')
    await expect(
      page.getByRole('heading', { name: 'Welcome back' }),
    ).toBeVisible()
  })
})

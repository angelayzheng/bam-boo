import { expect, test } from '@playwright/test'
import { AuthPage } from '../support/pages/auth.page'
import { ProfilePage } from '../support/pages/profile.page'
import { freezeBrowserClock } from '../support/clock'
import { PASSWORD, USERS, uniqueUsername } from '../support/constants'

test.describe('sign up', () => {
  test('creates a minimal account without an email', async ({ page }) => {
    await freezeBrowserClock(page)
    const username = uniqueUsername('minimal')
    const auth = new AuthPage(page)
    await auth.gotoSignup()
    await page.locator('#username').fill(username)
    await page.locator('#password').fill(PASSWORD)
    await page.locator('#confirmation').fill(PASSWORD)
    await auth.submitButton().click()

    const profile = new ProfilePage(page)
    await profile.expectLoaded(username)
    await expect(profile.accountDetails()).toContainText('No email provided')
  })

  test('creates an account with an email and a signup group', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    const username = uniqueUsername('grouped')
    const auth = new AuthPage(page)
    await auth.gotoSignup()

    await page.locator('#username').fill(username)
    await page.locator('#email').fill(`${username}@example.test`)
    await page.locator('#group').selectOption({ label: 'Team Kale' })
    await page.locator('#password').fill(PASSWORD)
    await page.locator('#confirmation').fill(PASSWORD)
    await auth.submitButton().click()

    const profile = new ProfilePage(page)
    await profile.expectLoaded(username)
    await expect(profile.accountDetails()).toContainText(
      `${username}@example.test`,
    )
  })

  test('reports mismatched passwords before calling the backend', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    const auth = new AuthPage(page)
    await auth.gotoSignup()
    await page.locator('#username').fill(uniqueUsername('mismatch'))
    await page.locator('#password').fill(PASSWORD)
    await page.locator('#confirmation').fill(`${PASSWORD}x`)
    await auth.submitButton().click()

    await expect(auth.error()).toHaveText('Your passwords do not match.')
    await expect(page).toHaveURL(/\/signup$/)
  })

  test('reports a duplicate username from the backend', async ({ page }) => {
    await freezeBrowserClock(page)
    const auth = new AuthPage(page)
    await auth.gotoSignup()
    await page.locator('#username').fill(USERS.player)
    await page.locator('#password').fill(PASSWORD)
    await page.locator('#confirmation').fill(PASSWORD)
    await auth.submitButton().click()

    await expect(auth.error()).toContainText(/already exists/i)
    await expect(page).toHaveURL(/\/signup$/)
  })

  test('retries the signup group list after a failure', async ({ page }) => {
    await freezeBrowserClock(page)
    let offline = true
    await page.route('**/api/users/groups/', (route) =>
      offline ? route.abort() : route.continue(),
    )

    const auth = new AuthPage(page)
    await auth.gotoSignup()
    const status = auth.groupsStatus()
    await expect(status.getByRole('button', { name: 'Retry' })).toBeVisible()

    offline = false
    await status.getByRole('button', { name: 'Retry' }).click()
    await expect(
      page.locator('#group option', { hasText: 'Team Kale' }),
    ).toHaveCount(1)
  })
})

import { expect, test, type Page } from '@playwright/test'
import { AuthPage } from '../support/pages/auth.page'
import { ProfilePage } from '../support/pages/profile.page'
import { freezeBrowserClock } from '../support/clock'
import { PASSWORD, USERS, uniqueUsername } from '../support/constants'

async function teamFor(page: Page, username: string): Promise<string> {
  return page.evaluate(async (name: string) => {
    const response = await fetch(`/api/users/${encodeURIComponent(name)}/`)
    const body = (await response.json()) as { team?: string }
    return body.team ?? ''
  }, username)
}

test.describe('authentication', () => {
  test('creates a minimal account without an email or group', async ({
    page,
  }) => {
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
    expect(await teamFor(page, username)).toBe('')
  })

  test('creates an account with an email and saves the signup group', async ({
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
    expect(await teamFor(page, username)).toBe('team-kale')
  })

  test('reports mismatched passwords and duplicate usernames', async ({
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

  test('rejects invalid or inactive credentials and expired sessions', async ({
    page,
    context,
  }) => {
    await freezeBrowserClock(page)
    const auth = new AuthPage(page)
    await auth.login(USERS.avatar, PASSWORD)

    await context.clearCookies()
    await page.goto('/profile')
    await expect(
      page.getByRole('heading', { name: 'Welcome back' }),
    ).toBeVisible()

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
})

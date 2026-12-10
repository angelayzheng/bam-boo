import { expect, test } from '@playwright/test'
import { AuthPage } from '../support/pages/auth.page'
import { ProfilePage } from '../support/pages/profile.page'
import { freezeBrowserClock } from '../support/clock'
import { PASSWORD, USERS } from '../support/constants'

test.describe('profile and avatars', () => {
  test('shows the account, progress, and best challenge scores', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    await new AuthPage(page).login(USERS.completed, PASSWORD)

    const profile = new ProfilePage(page)
    await profile.expectLoaded(USERS.completed)
    await expect(profile.accountDetails()).toContainText(USERS.completed)
    await expect(profile.stat('Total score')).toHaveText('2')
    await expect(profile.stat('Completed challenges')).toHaveText('1')
    await expect(profile.scoreTable()).toContainText('Charged Twice')
  })

  test('saves an avatar change and keeps it after a reload', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    await new AuthPage(page).login(USERS.avatar, PASSWORD)

    const profile = new ProfilePage(page)
    await profile.expectLoaded(USERS.avatar)
    await profile.selectAvatar('Autumn')
    await expect(
      page.locator('img[src*="/static/users/avatars/autumn.svg"]').first(),
    ).toBeVisible()

    await page.reload()
    await profile.expectLoaded(USERS.avatar)
    await expect(profile.avatarButton('Autumn')).toHaveAttribute(
      'aria-pressed',
      'true',
    )
  })

  test('retries the avatar catalog and the profile read after failures', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    let catalogOffline = true
    await page.route('**/api/avatars/', (route) =>
      catalogOffline ? route.abort() : route.continue(),
    )

    await new AuthPage(page).login(USERS.completed, PASSWORD)
    const profile = new ProfilePage(page)
    await profile.expectLoaded(USERS.completed)

    await expect(
      page.getByRole('button', { name: 'Retry avatars' }),
    ).toBeVisible()
    catalogOffline = false
    await page.getByRole('button', { name: 'Retry avatars' }).click()
    await expect(profile.avatarButton('Autumn')).toBeVisible()

    let profileOffline = true
    await page.route('**/api/users/*/profile/', (route) =>
      profileOffline ? route.abort() : route.continue(),
    )
    await page.reload()
    await expect(profile.error()).toBeVisible()

    profileOffline = false
    await page.getByRole('button', { name: 'Try again' }).click()
    await expect(profile.stat('Total score')).toHaveText('2')
  })
})

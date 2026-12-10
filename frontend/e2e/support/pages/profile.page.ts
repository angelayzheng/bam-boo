import { expect, type Page } from '@playwright/test'

export class ProfilePage {
  private readonly page: Page

  constructor(page: Page) {
    this.page = page
  }

  async goto(): Promise<void> {
    await this.page.goto('/profile')
  }

  async expectLoaded(username?: string): Promise<void> {
    await expect(
      this.page.getByRole('heading', { name: 'My Profile' }),
    ).toBeVisible()
    if (username) {
      await expect(
        this.page.getByRole('link', { name: username, exact: true }),
      ).toBeVisible()
    }
  }

  avatarButton(label: string) {
    return this.page.getByRole('button', { name: `${label} avatar` })
  }

  async selectAvatar(label: string): Promise<void> {
    await this.avatarButton(label).click()
    await expect(this.avatarButton(label)).toHaveAttribute(
      'aria-pressed',
      'true',
    )
  }

  stat(label: string) {
    return this.page
      .locator('dl > div')
      .filter({ has: this.page.getByText(label, { exact: true }) })
      .locator('dd')
  }

  accountDetails() {
    return this.page.getByRole('region', { name: 'Account details' })
  }

  scoreTable() {
    return this.page.getByRole('table')
  }

  logoutButton() {
    return this.page.getByRole('button', { name: /^Log out/ })
  }

  async logout(): Promise<void> {
    await this.logoutButton().click()
    await expect(this.page).toHaveURL(/\/login$/)
  }

  error() {
    return this.page.getByRole('alert')
  }

  avatarImages() {
    return this.page.locator('img[src*="/static/users/avatars/"]')
  }
}

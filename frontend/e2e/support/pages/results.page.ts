import { expect, type Page } from '@playwright/test'

export class ResultsPage {
  private readonly page: Page

  constructor(page: Page) {
    this.page = page
  }

  async expectComplete(): Promise<void> {
    await expect(this.page).toHaveURL(/\/complete$/)
    await expect(
      this.page.getByRole('heading', { name: /Beautifully handled|Good work/ }),
    ).toBeVisible()
  }

  stars() {
    return this.page.getByLabel(/out of 3 stars earned/)
  }

  achievement(title: string) {
    return this.page
      .getByRole('heading', { name: title, level: 2 })
      .locator('..')
  }

  status(text: string | RegExp) {
    return this.page.getByRole('status').filter({ hasText: text })
  }

  loginToSave() {
    return this.page.getByRole('button', { name: 'Log in to save your score' })
  }

  viewProfile() {
    return this.page.getByRole('button', { name: 'View profile' })
  }

  backToCalendar() {
    return this.page.getByRole('button', { name: 'Back to calendar' })
  }

  retryChallenge() {
    return this.page.getByRole('button', { name: 'Retry challenge' })
  }
}

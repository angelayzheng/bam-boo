import { expect, type Page } from '@playwright/test'

export class HomePage {
  private readonly page: Page

  constructor(page: Page) {
    this.page = page
  }

  async goto(): Promise<void> {
    await this.page.goto('/')
  }

  async expectLoaded(): Promise<void> {
    await expect(
      this.page.getByRole('heading', { level: 1, name: 'Forgot Password x3' }),
    ).toBeVisible()
  }

  startButton() {
    return this.page.getByRole('button', { name: /Start Today.s Challenge/i })
  }

  async start(): Promise<void> {
    await this.startButton().click()
  }

  navLink(name: string | RegExp) {
    return this.page.getByRole('link', { name })
  }

  monthHeading(name: string) {
    return this.page.getByRole('heading', { level: 2, name })
  }

  streak() {
    return this.page.getByText(/\d+-day streak/)
  }

  previousMonth() {
    return this.page.getByRole('button', { name: 'Previous month' })
  }

  nextMonth() {
    return this.page.getByRole('button', { name: 'Next month' })
  }

  day(name: string | RegExp) {
    return this.page.getByRole('button', { name })
  }

  leaderboardRow(name: string) {
    return this.page.getByRole('listitem').filter({ hasText: name })
  }
}

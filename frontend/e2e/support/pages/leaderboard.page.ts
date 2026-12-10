import { expect, type Page } from '@playwright/test'

export class LeaderboardPage {
  private readonly page: Page

  constructor(page: Page) {
    this.page = page
  }

  async goto(): Promise<void> {
    await this.page.goto('/leaderboard')
    await expect(
      this.page.getByRole('heading', { level: 1, name: 'Leaderboard' }),
    ).toBeVisible()
  }

  rows() {
    return this.page.getByRole('listitem')
  }

  row(name: string) {
    return this.rows().filter({ hasText: name })
  }

  retry() {
    return this.page.getByRole('button', { name: 'Retry leaderboard' })
  }
}

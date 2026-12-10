import { expect, type Page } from '@playwright/test'

export class ChallengesPage {
  private readonly page: Page

  constructor(page: Page) {
    this.page = page
  }

  async goto(): Promise<void> {
    await this.page.goto('/challenges')
    await expect(
      this.page.getByRole('heading', { name: 'All Challenges' }),
    ).toBeVisible()
  }

  nameInput() {
    return this.page.getByLabel('Challenge name or keywords')
  }

  categorySelect() {
    return this.page.getByLabel('Category')
  }

  difficultySelect() {
    return this.page.getByLabel('Difficulty')
  }

  dateInput() {
    return this.page.getByLabel('Challenge date')
  }

  async search(): Promise<void> {
    await this.page.getByRole('button', { name: 'Search', exact: true }).click()
  }

  async searchByName(name: string): Promise<void> {
    await this.nameInput().fill(name)
    await this.search()
  }

  async clear(): Promise<void> {
    await this.page.getByRole('button', { name: 'Clear filters' }).click()
  }

  card(name: string) {
    return this.page.getByRole('listitem').filter({ hasText: name })
  }

  async openCard(name: string): Promise<void> {
    await this.page.getByRole('button', { name: `Play ${name}` }).click()
  }
}

import { expect, type Page } from '@playwright/test'

export class ChallengePage {
  private readonly page: Page

  constructor(page: Page) {
    this.page = page
  }

  async goto(slug: string): Promise<void> {
    await this.page.goto(`/challenges/${slug}`)
  }

  async expectToneStage(): Promise<void> {
    await expect(this.page.getByText('Opening statement')).toBeVisible()
    await expect(this.page.locator('#tone')).toBeVisible()
  }

  toneInput() {
    return this.page.locator('#tone')
  }

  async submitTone(answer: string): Promise<void> {
    await this.toneInput().fill(answer)
    await this.page.getByRole('button', { name: 'Submit' }).click()
  }

  async expectConversation(): Promise<void> {
    await expect(this.page.getByText(/Tone accepted:/)).toBeVisible()
    await expect(
      this.page.locator('input[name="response"]').first(),
    ).toBeVisible()
  }

  respondButton() {
    return this.page.getByRole('button', { name: 'Respond', exact: true })
  }

  continueButton() {
    return this.page.getByRole('button', { name: 'Continue', exact: true })
  }

  async respondWithFirstChoice(): Promise<void> {
    const choice = this.page.locator('input[name="response"]').first()
    await choice.check()
    await this.respondButton().click()
    await expect(this.respondButton().or(this.continueButton())).toBeVisible()
  }

  async finishConversation(): Promise<void> {
    for (let step = 0; step < 8; step += 1) {
      if (await this.continueButton().isVisible()) break
      await this.respondWithFirstChoice()
    }
    await expect(this.continueButton()).toBeVisible()
    await this.continueButton().click()
    await expect(this.page.locator('#next-action')).toBeVisible()
  }

  async submitAction(answer: string): Promise<void> {
    await this.page.locator('#next-action').fill(answer)
    await this.page.getByRole('button', { name: 'Finish' }).click()
    await expect(this.page).toHaveURL(/\/complete$/)
  }

  /** Play the bundled demo from the tone stage to the results page. */
  async completeCorrectly(action = 'reset password'): Promise<void> {
    await this.expectToneStage()
    await this.submitTone('frustrated')
    await this.expectConversation()
    await this.finishConversation()
    await this.submitAction(action)
  }

  error() {
    return this.page.getByRole('alert')
  }
}

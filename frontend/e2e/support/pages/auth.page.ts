import { expect, type Page } from '@playwright/test'

interface SignupOptions {
  username: string
  password: string
  email?: string
  group?: string
  confirmation?: string
}

export class AuthPage {
  private readonly page: Page

  constructor(page: Page) {
    this.page = page
  }

  async gotoLogin(): Promise<void> {
    await this.page.goto('/login')
    await expect(this.page.locator('#username')).toBeVisible()
  }

  async gotoSignup(): Promise<void> {
    await this.page.goto('/signup')
    await expect(this.page.locator('#username')).toBeVisible()
  }

  async login(username: string, password: string): Promise<void> {
    await this.gotoLogin()
    await this.page.locator('#username').fill(username)
    await this.page.locator('#password').fill(password)
    await this.submitButton().click()
    await expect(this.page).toHaveURL(/\/profile$/)
  }

  async signup(options: SignupOptions): Promise<void> {
    await this.gotoSignup()
    await this.page.locator('#username').fill(options.username)
    if (options.email !== undefined) {
      await this.page.locator('#email').fill(options.email)
    }
    if (options.group !== undefined) {
      await this.page.locator('#group').selectOption({ label: options.group })
    }
    await this.page.locator('#password').fill(options.password)
    await this.page
      .locator('#confirmation')
      .fill(options.confirmation ?? options.password)
    await this.submitButton().click()
  }

  submitButton() {
    return this.page
      .locator('form')
      .getByRole('button', { name: /Log in|Create account/ })
  }

  error() {
    return this.page.getByRole('alert')
  }

  groupsStatus() {
    return this.page.locator('#group-status')
  }
}

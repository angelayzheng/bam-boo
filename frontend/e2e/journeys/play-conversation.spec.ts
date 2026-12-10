import { expect, test } from '@playwright/test'
import { ChallengePage } from '../support/pages/challenge.page'
import { freezeBrowserClock } from '../support/clock'
import { CHALLENGES } from '../support/constants'

test.describe('conversation branches', () => {
  test('appends a chosen branch and advances to the action stage', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    const challenge = new ChallengePage(page)
    await challenge.goto(CHALLENGES.forgot)
    await challenge.expectToneStage()
    await challenge.submitTone('frustrated')
    await challenge.expectConversation()

    const history = page
      .getByRole('region', { name: 'Conversation history' })
      .getByRole('listitem')
    await expect(history).toHaveCount(1)

    await page.locator('input[name="response"]').nth(1).check()
    await challenge.respondButton().click()
    await expect(history).toHaveCount(3)

    await challenge.finishConversation()
    await expect(page.locator('#next-action')).toBeVisible()
  })

  test('requires a chosen response before responding', async ({ page }) => {
    await freezeBrowserClock(page)
    const challenge = new ChallengePage(page)
    await challenge.goto(CHALLENGES.forgot)
    await challenge.expectToneStage()
    await challenge.submitTone('frustrated')
    await challenge.expectConversation()

    await expect(challenge.respondButton()).toBeDisabled()
    await page.locator('input[name="response"]').first().check()
    await expect(challenge.respondButton()).toBeEnabled()
  })
})

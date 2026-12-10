import { expect, test } from '@playwright/test'
import { ChallengePage } from '../support/pages/challenge.page'
import { freezeBrowserClock } from '../support/clock'
import { CHALLENGES } from '../support/constants'

test.describe('challenge errors', () => {
  test('retries an incorrect tone and reports an unknown tone', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    const challenge = new ChallengePage(page)
    await challenge.goto(CHALLENGES.forgot)
    await challenge.expectToneStage()

    await challenge.submitTone('happy')
    await expect(
      page.getByText('Not quite. Listen again and try another word.'),
    ).toBeVisible()

    await challenge.submitTone('xyzzy')
    await expect(
      challenge.error().filter({
        hasText: 'Tone not recognized. Try another word or phrase.',
      }),
    ).toBeVisible()

    await challenge.submitTone('frustrated')
    await challenge.expectConversation()
  })

  test('retries a failed challenge load and reports an unknown challenge', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    let offline = true
    await page.route('**/api/challenges/*/attempts/', (route) =>
      offline ? route.abort() : route.continue(),
    )

    const challenge = new ChallengePage(page)
    await challenge.goto(CHALLENGES.forgot)
    await expect(
      page.getByRole('button', { name: 'Retry loading' }),
    ).toBeVisible()

    offline = false
    await page.getByRole('button', { name: 'Retry loading' }).click()
    await challenge.expectToneStage()

    await challenge.goto('does-not-exist')
    await expect(
      page.getByRole('alert').filter({
        hasText: 'This challenge could not be found.',
      }),
    ).toBeVisible()
  })
})

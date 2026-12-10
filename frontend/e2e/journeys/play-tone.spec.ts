import { expect, test } from '@playwright/test'
import { ChallengePage } from '../support/pages/challenge.page'
import { freezeBrowserClock } from '../support/clock'
import { CHALLENGES } from '../support/constants'

test.describe('tone grading', () => {
  test('lets a learner retry an incorrect but known tone', async ({ page }) => {
    await freezeBrowserClock(page)
    const challenge = new ChallengePage(page)
    await challenge.goto(CHALLENGES.forgot)
    await challenge.expectToneStage()

    await challenge.submitTone('happy')
    await expect(
      page.getByText('Not quite. Listen again and try another word.'),
    ).toBeVisible()
    await expect(challenge.toneInput()).toBeVisible()

    await challenge.submitTone('frustrated')
    await challenge.expectConversation()
  })

  test('reports an unrecognized tone answer', async ({ page }) => {
    await freezeBrowserClock(page)
    const challenge = new ChallengePage(page)
    await challenge.goto(CHALLENGES.forgot)
    await challenge.expectToneStage()

    await challenge.submitTone('xyzzy')
    await expect(
      challenge.error().filter({
        hasText: 'Tone not recognized. Try another word or phrase.',
      }),
    ).toBeVisible()
    await expect(challenge.toneInput()).toBeVisible()

    await challenge.submitTone('frustrated')
    await challenge.expectConversation()
  })
})

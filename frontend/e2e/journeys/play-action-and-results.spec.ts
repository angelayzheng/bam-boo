import { expect, test } from '@playwright/test'
import { ChallengePage } from '../support/pages/challenge.page'
import { ResultsPage } from '../support/pages/results.page'
import { freezeBrowserClock } from '../support/clock'
import { CHALLENGES } from '../support/constants'

test.describe('action grading and results', () => {
  test('awards the tone and action achievements for a correct run', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    const challenge = new ChallengePage(page)
    await challenge.goto(CHALLENGES.forgot)
    await challenge.completeCorrectly()

    const results = new ResultsPage(page)
    await results.expectComplete()
    await expect(results.stars()).toHaveAttribute(
      'aria-label',
      /[23] out of 3 stars earned/,
    )
    await expect(results.achievement('Read the tone')).toContainText(
      'You recognized the customer’s emotional tone.',
    )
    await expect(results.achievement('Correct next step')).toContainText(
      'You identified the next step: reset password.',
    )
    await expect(results.status(/kept in this browser session/)).toBeVisible()
  })

  test('explains the expected action when the action is wrong', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    const challenge = new ChallengePage(page)
    await challenge.goto(CHALLENGES.forgot)
    await challenge.completeCorrectly('unrelated answer')

    const results = new ResultsPage(page)
    await results.expectComplete()
    await expect(results.stars()).toHaveAttribute(
      'aria-label',
      /[12] out of 3 stars earned/,
    )
    await expect(results.achievement('Correct next step')).toContainText(
      'Expected next step: reset password.',
    )
  })
})

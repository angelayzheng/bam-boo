import { expect, test } from '@playwright/test'
import { ChallengePage } from '../support/pages/challenge.page'
import { freezeBrowserClock } from '../support/clock'
import { CHALLENGES } from '../support/constants'

test.describe('challenge detail', () => {
  test('loads a playable challenge from a direct slug', async ({ page }) => {
    await freezeBrowserClock(page)
    const challenge = new ChallengePage(page)
    await challenge.goto(CHALLENGES.forgot)

    await challenge.expectToneStage()
    await expect(
      page.getByRole('heading', { level: 1, name: 'Forgot Password x3' }),
    ).toBeVisible()
    await expect(page.getByText('Thursday, December 3, 2026')).toBeVisible()
  })

  test('reports an unknown challenge', async ({ page }) => {
    await freezeBrowserClock(page)
    const challenge = new ChallengePage(page)
    await challenge.goto('does-not-exist')

    await expect(
      page.getByRole('alert').filter({
        hasText: 'This challenge could not be found.',
      }),
    ).toBeVisible()
  })

  test('reports a metadata-only placeholder as unimplemented', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    const challenge = new ChallengePage(page)
    await challenge.goto(CHALLENGES.placeholder)

    await expect(
      page.getByText(
        'This challenge is a placeholder and is not yet implemented.',
      ),
    ).toBeVisible()
    await expect(
      page.getByRole('heading', { level: 1, name: 'Placeholder Challenge' }),
    ).toBeVisible()
  })

  test('falls back to home for an invalid challenge path', async ({ page }) => {
    await freezeBrowserClock(page)
    await page.goto('/challenges/foo/bar')

    await expect(
      page.getByRole('heading', { level: 1, name: 'Forgot Password x3' }),
    ).toBeVisible()
  })
})

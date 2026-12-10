import { expect, test } from '@playwright/test'
import { ChallengesPage } from '../support/pages/challenges.page'
import { freezeBrowserClock } from '../support/clock'

test.describe('challenge catalog search', () => {
  test('loads every challenge and supports name, category, difficulty, date, and clear', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    const challenges = new ChallengesPage(page)
    await challenges.goto()

    await expect(page.getByText('3 challenges found')).toBeVisible()
    await expect(challenges.card('Forgot Password x3')).toBeVisible()
    await expect(challenges.card('Charged Twice')).toBeVisible()
    await expect(challenges.card('Placeholder Challenge')).toBeVisible()

    await challenges.searchByName('charged')
    await expect(page.getByText('1 challenge found')).toBeVisible()
    await expect(challenges.card('Charged Twice')).toBeVisible()
    await expect(challenges.card('Forgot Password x3')).toHaveCount(0)
    await expect(challenges.card('Placeholder Challenge')).toHaveCount(0)

    await challenges.clear()
    await expect(page.getByText('3 challenges found')).toBeVisible()

    await challenges.categorySelect().selectOption({ label: 'Account Help' })
    await challenges.search()
    await expect(page.getByText('2 challenges found')).toBeVisible()
    await expect(challenges.card('Forgot Password x3')).toBeVisible()
    await expect(challenges.card('Charged Twice')).toBeVisible()
    await expect(challenges.card('Placeholder Challenge')).toHaveCount(0)

    await challenges.clear()
    await challenges.difficultySelect().selectOption('2')
    await challenges.search()
    await expect(page.getByText('2 challenges found')).toBeVisible()
    await expect(challenges.card('Charged Twice')).toBeVisible()
    await expect(challenges.card('Placeholder Challenge')).toBeVisible()
    await expect(challenges.card('Forgot Password x3')).toHaveCount(0)

    await challenges.clear()
    await challenges.dateInput().fill('2026-12-02')
    await challenges.search()
    await expect(page.getByText('1 challenge found')).toBeVisible()
    await expect(challenges.card('Charged Twice')).toBeVisible()
    await expect(challenges.card('Forgot Password x3')).toHaveCount(0)
    await expect(challenges.card('Placeholder Challenge')).toHaveCount(0)
  })

  test('opens a playable challenge and reports a placeholder', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    const challenges = new ChallengesPage(page)
    await challenges.goto()

    await challenges.openCard('Charged Twice')
    await expect(page).toHaveURL(/\/challenges\/charged-twice$/)
    await expect(page.getByText('Opening statement')).toBeVisible()

    await challenges.goto()
    await challenges.openCard('Placeholder Challenge')
    await expect(page).toHaveURL(/\/challenges\/placeholder-challenge$/)
    await expect(
      page.getByText(
        'This challenge is a placeholder and is not yet implemented.',
      ),
    ).toBeVisible()
  })

  test('shows an empty result and retries after a search failure', async ({
    page,
  }) => {
    await freezeBrowserClock(page)
    const challenges = new ChallengesPage(page)
    await challenges.goto()

    await challenges.searchByName('no-such-challenge')
    await expect(
      page.getByText(
        'No challenges found. Try a different name or clear your filters.',
      ),
    ).toBeVisible()

    let offline = true
    await page.route(/\/api\/challenges\/(\?.*)?$/, (route) =>
      offline ? route.abort() : route.continue(),
    )
    await challenges.nameInput().fill('')
    await challenges.search()
    await expect(
      page.getByRole('button', { name: 'Retry search' }),
    ).toBeVisible()

    offline = false
    await page.getByRole('button', { name: 'Retry search' }).click()
    await expect(page.getByText('3 challenges found')).toBeVisible()
  })
})

# Frontend Clean Architecture Migration Plan

**Status:** Complete · **Scope:** `frontend/src` · **New dependencies:** none

## Summary

The React pages started out as monolithic components of 230–375 lines. Each one mixed domain rules, network calls, browser state and JSX, which made the rules hard to test without a browser and fragile to edit.

The frontend now follows Clean Architecture (Martin, *Clean Architecture*, Ch. 22). The core rule is that **source code dependencies point inward only**. The challenge flow was migrated first as the reference slice. Results, auth, profile, home, the All Challenges catalog and the shared avatar slice then followed the same pattern.

## Data flow

```mermaid
flowchart TD
    User["User action"] --> View["View (<feature>/components/*)"]
    View -->|callback| Ctrl["Controller + hook (pages/*Page.tsx, use*Flow.ts)"]
    Ctrl -->|InputData| UC["Interactor (<feature>/useCases/<useCase>/)"]
    UC --> Ent["Entity (src/entities/*.ts)"]
    UC --> Gw[/"Gateway interface (<feature>/boundaries/)"/]
    Gw --> Impl["Gateway impl (<feature>/dataAccessInterface/)"]
    Impl --> Backend[("Django API / browser APIs")]
    UC --> Pres["Presenter: OutputData → ViewModel"]
    Pres --> View
```

## Layers and conventions

Each route has a slice under `src/<feature>/` containing `boundaries/`, `dataAccessInterface/`, `viewModels/`, `useCases/` and `components/`. The slices are `challenge`, `results`, `auth`, `profile`, `home`, `challengeCatalog` and `avatar`.

Code shared across features lives in these places:
- **Entities:** `src/entities/`
- **Page controllers and hooks:** `src/pages/`
- **Shell UI and routing:** `src/components/` and `src/routes.ts`
- **HTTP/CSRF client:** `src/dataAccessInterface/`
- **Shared formatters:** `src/viewModels/`

| Layer | Location | Naming | May import |
| --- | --- | --- | --- |
| Entities | `src/entities/` | camelCase noun (`challengeSession.ts`) + `types.ts` | `types.ts` only |
| Use cases | `<feature>/useCases/<useCase>/` | `<useCase>Interactor.ts`, `<useCase>Boundaries.ts`, `<useCase>Presenter.ts` | entities, `<feature>/boundaries/` |
| Boundaries | `<feature>/boundaries/` | `*OutputBoundary.ts`, `dataAccessInterfaces.ts` | entities |
| Data access | `<feature>/dataAccessInterface/` | `*GatewayApi.ts`, `*Storage.ts` | boundaries, entities, shared HTTP client |
| View models | `<feature>/viewModels/` (or `src/viewModels/` if shared) | `<feature>ViewModel.ts` | boundaries, entities |
| Controllers and views | `src/pages/`, `<feature>/components/` | `*Page.tsx`, `use*Flow.ts`, view components | all inner layers |

Interactors are plain TypeScript, with no React, `fetch` or DOM. Each presenter sits next to its use case and produces display-ready view models. Components only turn props into JSX. Page controllers only handle `AbortController`s, scrolling and navigation.

## Lessons from the pilot

1. **One folder per use case.** The challenge flow started with one interactor that had 8 methods, and it became a bottleneck. Splitting it by intent (`startChallenge/`, `submitTone/`, and so on) gives each file one reason to change and lets each step be tested on its own.
2. **Share entities through a plain TypeScript store, not React refs.** When several interactors need the same active entity, use a closure store such as `challenge/useCases/sessionStore.ts`. Reading refs or mutating state inside `useMemo` triggers Oxlint `react/refs` and `react/immutability` warnings.
3. **Pages load their own data.** A `Start*` or `Load*` use case owns loading, error and retry for its page. If the data was just loaded, pass it in as an optional seed to avoid fetching it twice. Opening the URL directly should still work without the seed.
4. **All formatting belongs in presenters.** Date labels, percentages and flags such as `conversationFinished` are computed in the presenter, not in JSX.
5. **Follow Node 24 type-stripping rules.** `node --test` runs `.ts` files without bundling, so declare class fields explicitly instead of using constructor parameter properties. Also add `.ts` extensions to relative imports (`allowImportingTsExtensions`).
6. **Move files and update imports in the same commit.** Moving modules without updating their importers and tests breaks the Vite bundle in `offline-layout.test.mjs` and test resolution in CI.

## Migrated slices

| Slice | Entities | Use cases | Gateways |
| --- | --- | --- | --- |
| Challenge | `challengeSession.ts` | `startChallenge`, `submitTone`, `advanceConversation`, `completeChallenge` | `challengeGatewayApi`, `attemptGatewayApi`, `attemptStorage`, `browserServices` |
| Results | `challengeResultSummary.ts` | `restoreChallengeResult`, `claimChallengeResult` | `resultClaimGatewayApi`, `resultStorageService` |
| Auth | `authCredentials.ts` | `restoreSession`, `authenticateUser`, `logoutUser`, `loadSignupGroups` | `authGatewayApi` |
| Profile | `userProfileProgress.ts` | `loadUserProfile`, `updateAvatar` | `profileGatewayApi` |
| Home | `dailyChallenge.ts`, `calendarEntry.ts`, `challengeStreak.ts` | `loadTodayChallenge`, `browseChallenges`, `loadLeaderboard`, `loadStreak` | `challengeApi` (calendar), `profileGatewayApi`, `leaderboardGatewayApi` |
| Catalog | — | `searchChallenges` | `challengeSearchGatewayApi` |
| Avatar | — | `loadAvatarCatalog` | avatar catalog gateway |

**Notes:**
- **Results:** `useResultsFlow` is composed in `App`, so claims keep going after the user leaves the results page.
- **Home calendar:** `browseChallenges` loads one month from `GET /api/calendar/`. The server decides each day's status and stars, and the frontend only displays them.
- **Streak:** The `loadStreak` use case computes it from `challenge_days` (`entities/challengeStreak.ts`). `pages/useStreak.ts` runs it once in `App` and passes the result to the header and `useHomeFlow`.
- **What isn't a use case:** Claim and achievement text (presenters), clearing the saved result on logout (a controller storage concern), navigation (routing), and rendering weekdays and stars (presenters).

## Per-feature playbook

1. **Gateway:** Move `fetch` and storage calls into `<feature>/dataAccessInterface/`, behind an interface in `<feature>/boundaries/`. The existing tests should pass with no logic changes.
2. **Entity:** Move state machines, calculations and validation into `src/entities/`. Test them in `tests/entities-*.test.mjs`.
3. **Interactors:** Add one folder per use case. Test the happy, error, abort and guard paths with fake gateways and output boundaries in `tests/<use-case>.test.mjs`.
4. **Presenter and hook:** Add the presenter (OutputData → ViewModel) and `pages/use<Feature>Flow.ts`, which wires everything together and cleans up on unmount.
5. **Views and docs:** Split the JSX into `<feature>/components/`, slim the page down to a thin controller, update `docs/ARCHITECTURE.md`, and pass CI.

## Why it paid off

When tone grading, action grading, stars and conversation traversal moved to the server, only the gateways and entities had to change. The views, page controllers, routing and presenters stayed the same. Today the frontend just sends answers and choices and renders the snapshots it gets back.

## Validation

Run these before every commit, from `frontend/` (the pre-commit hook does this too):

```bash
npm test && npm run build && npm run lint && npm run lint:js
```

## References

- Robert C. Martin, ["The Clean Architecture"](https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html) (2012)
- Robert C. Martin, [*Clean Architecture*, Ch. 22](https://www.informit.com/articles/article.aspx?p=2832399) (2017)
- Growin, ["Using a Clean Architecture with React"](https://www.growin.com/how-to-use-a-clean-architecture-with-react)
- [`falsy/react-with-clean-architecture`](https://github.com/falsy/react-with-clean-architecture)
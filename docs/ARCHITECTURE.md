# Architecture

## Overview

bam-_boo_! has two services that run separately in development:

- **Frontend:** React + TypeScript, built and served by Vite on `localhost:5173`.
- **Backend:** Django on `127.0.0.1:8000`. It serves the JSON API and the Django admin, and stores data in SQLite.

Each service has its own toolchain for development, testing and builds.

## System boundary

```mermaid
flowchart LR
    Browser[Web browser] --> Frontend[React + Vite\nlocalhost:5173]
    Frontend -->|/api/, /media/, /static/ proxied| Backend[Django\n127.0.0.1:8000]
    Backend --> Database[(SQLite)]
```

Vite proxies `/api/`, `/media/` and `/static/` to Django, so the browser fetches JSON, transcripts, MP3s and avatar sprites from its own origin. Django also allows the Vite origin through `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS`. Sending requests from the frontend straight to port 8000 isn't supported. Django's built-in media and static serving is for development only. In production, nginx serves the frontend, static files and media itself (see [Production deployment](#production-deployment)).

## Repository structure

```text
.githooks/pre-commit         Runs the CI checks locally before each commit
.github/
  workflows/ci.yml           GitHub Actions frontend and backend jobs
  workflows/deploy.yml       Deploys main to Fly.io
  CODEOWNERS                 Review ownership for frontend, backend, docs, and config
  pull_request_template.md   PR description template
backend/
  challenges/                Challenge catalogue, conversation trees, search, calendar, imports, admin upload, validation
    domain/ useCases/ adapters/
    source_data/challenges/  Authored challenge packages (forgot-password-x3, charged-twice)
    source_data/challenge_titles.json  Metadata-only title backlog
  play/                      Challenge runs, grading, attempts, and scoring
    domain/ useCases/ adapters/
  users/                     Profiles, avatar catalog, progress API, and session auth
    domain/ useCases/ adapters/
    static/users/avatars/    Versioned SVG avatar sprites
  tone/                      Numberbatch word-vector storage and the load_vectors command
    domain/ useCases/ adapters/
  config/                    settings.py, production.py, e2e.py (isolated E2E settings), urls.py, container.py (dependency wiring), clock.py (AnchoredClock), asgi.py, wsgi.py
  testsupport/               Shared backend test helpers
  testArchitecture.py        Backend layer-dependency checks
  media/challenges/          Published challenge media (local, not committed)
  .e2e/                      Isolated E2E database and media (generated, not committed)
  db.sqlite3                 Local database (not committed)
  manage.py  requirements.txt  pyproject.toml (Black config)
deploy/
  nginx.conf                 Production nginx configuration
  start.sh                   Production container startup script
docs/
  ARCHITECTURE.md            This document
  CHALLENGES.md              Challenge package format and import workflow
  CONTRIBUTING.md            Naming, commit, and PR guidelines
  DEPLOYMENT.md              Fly.io setup and maintenance
  SETUP.md                   Local setup and run instructions
frontend/
  e2e/                       Playwright browser journeys, page adapters, fixtures, and the use-case coverage guard
  src/
    main.tsx  app.tsx  routes.ts  index.css
    entities/                Framework-free domain types and rules
    dataAccessInterface/     Shared JSON/CSRF HTTP client and ApiError
    viewModels/              Cross-feature formatting (challenge dates, avatars)
    components/              Shared UI, avatar renderer, icons
    pages/                   Route pages plus their composition hooks (use*Flow.ts, useStreak.ts, useAvatarCatalog.ts)
    auth/ avatar/ challenge/ challengeCatalog/ home/ profile/ results/
                             Feature slices: boundaries/, components/, dataAccessInterface/, viewModels/, useCases/
    assets/                  Images, SVGs, streak artwork, and the bundled avatar fallback
  tests/                     Entity, use case, gateway, view-model, API, and offline-layout tests
  package.json  playwright.config.ts  vite.config.ts  prettier.config.ts  .oxlintrc.json  tsconfig*.json
scripts/normalize_audio.py   Loudness-normalizes challenge MP3s
Dockerfile                   Production image: Vite build, collected static files, nginx and Gunicorn
fly.toml                     Fly.io app config (one Machine, /data volume)
AGENTS.md  CLAUDE.md         Instructions for AI coding assistants
LICENSE                      MIT
```

## Tooling and CI

**CI:** `.github/workflows/ci.yml` runs on pushes, pull requests and manual dispatch, using separate Ubuntu jobs. Both jobs must pass before a PR can merge. npm and pip downloads are cached by their dependency files.

- **Frontend job (Node 24):** runs `npm ci`, tests with built-in coverage, Prettier, Oxlint and the production build.
- **Backend job (Python 3.14):** installs the pinned requirements, then runs Django checks, Black, the missing-migration check and Django tests with coverage on an isolated test database. It needs no database service or secrets.
- **Coverage:** Report-only. No threshold fails the build yet.
- **Playwright:** The browser suite is a local, opt-in check and isn't run or required by CI (see [End-to-end tests](#end-to-end-tests)).

**Pre-commit hook:** `.githooks/pre-commit` runs the same checks as CI against the whole working tree, including unstaged changes. Turn it on once per clone, after installing dependencies, with `git config --local core.hooksPath .githooks`.

- **Node:** If the shell has no Node 24, the hook loads one through nvm.
- **Python:** The hook uses `backend/.venv/bin/python` (a Linux virtual environment when developing in WSL). Set `BACKEND_PYTHON` to use a different interpreter.
- **Behavior:** The hook stops at the first failure and never edits or stages files. If the local npm launchers (Prettier, Oxlint, TypeScript, Vite) are missing, reinstall the dev dependencies in the committing terminal; the hook won't download them.
- **Line endings:** `.gitattributes` keeps hook scripts on LF line endings.

**Formatting:**
- **Backend:** Black, configured in `backend/pyproject.toml`.
- **Frontend:** Prettier with `prettier-plugin-tailwindcss`, plus Oxlint for TypeScript and JavaScript.

**Windows:** WSL is recommended, because it matches the Linux environment CI uses. Native Windows development is also supported; the PowerShell commands are in [SETUP.md](SETUP.md).

## Production deployment

`.github/workflows/deploy.yml` deploys every update to `main` to Fly.io. Setup and maintenance steps are in [DEPLOYMENT.md](DEPLOYMENT.md).

- **Credentials:** The workflow uses the `FLY_APP_NAME` repository variable and the app-scoped `FLY_API_TOKEN` repository secret.
- **Image:** The root `Dockerfile` builds the Vite assets and collects Django's static files into one image.
- **Request path:** Cloudflare proxies the public hostname. Fly Proxy terminates TLS and routes requests to nginx on port 8080. nginx serves the React app with a history fallback, Django static files at `/static/` and challenge media at `/media/`. It forwards `/api/` and `/admin/` to Gunicorn on loopback.
- **Settings:** Django runs with `config.production`, which loads the secret key and custom hostnames from Fly and sets secure session and CSRF cookies for same-origin requests.
- **Storage:** `fly.toml` runs one Machine with a volume mounted at `/data`. The volume keeps SQLite, published media and installed challenge source packages together.
- **Startup:** The startup script checks that the volume is mounted and applies migrations before starting the web servers. Fly checks `/api/health/` during each deploy.
- **Challenge packages:** Bundled packages ship in the image but are published separately from code releases.

## Frontend

The frontend follows Clean Architecture, with dependencies pointing inward:

- **Entities and view models** (`entities/`, `viewModels/`): framework-free.
- **Feature slices:** each slice has its own use cases (one folder per use case, holding its interactor, boundaries and presenter), gateway interfaces under `boundaries/`, and gateway implementations under `dataAccessInterface/`.
- **Pages:** `pages/*Page.tsx` files are thin controllers. Their matching `use*Flow.ts` hooks wire presenters, gateways and interactors together.
- **Tests:** interactors and entities are unit-tested with fakes, with no React, browser or server.

**Styling:** Tailwind through `@tailwindcss/vite`. Design tokens (colors, font, radius, shadow, animation) are defined in the `@theme` block of `index.css`. Use token classes such as `bg-beige` and `text-orange` instead of hex values, and only add custom CSS when a utility class can't do the job.

**Build config:**
- **`allowImportingTsExtensions`:** `tsconfig.app.json` enables this so that both `tsc` and Node 24's type-stripping test runner can resolve explicit `.ts` imports.
- **File watching:** Vite polls for changes so that edits in mounted Windows workspaces are picked up. Restart Vite after changing this setting.

**npm scripts** (run from `frontend/`):
- **`dev`:** Vite dev server on port 5173.
- **`test`:** Node 24 test runner.
- **`test:e2e`:** reset the isolated E2E database and run every Playwright journey against the Django and Vite dev servers. `test:e2e:ui`, `test:e2e:headed` and `test:e2e:report` are the debugging variants.
- **`e2e:prepare`:** migrate, import the bundled challenges, load the small tone-vector fixture and seed accounts, without running the browser suite.
- **`typecheck:e2e`:** type-check the Playwright config, page adapters and specs.
- **`build`:** type check plus production build to `dist/`.
- **`lint`:** Prettier check.
- **`lint:js`:** Oxlint.
- **`format`:** Prettier write with Tailwind class sorting.
- **`preview`:** serve the production build locally.

### Routes

| Route | Page |
| --- | --- |
| `/` | Home: calendar, today's challenge, leaderboard |
| `/challenges` | All Challenges catalog and search |
| `/challenges/:slug` | Challenge run |
| `/challenges/:slug/complete` | Results |
| `/leaderboard` | Leaderboard |
| `/login`, `/signup` | `authPage.tsx` (signed-in users see their profile instead) |
| `/profile` | `profilePage.tsx` (shows the login form when signed out) |

Routing uses browser history. The `/challenges` and `/leaderboard` routes also accept a trailing slash. In the shared navbar, a normal click goes through the app router, while a modified click (such as Cmd-click to open a new tab) keeps the browser's default behavior.

### App shell

`main.tsx` mounts `App`, loads `index.css` and renders the shared footer.

`app.tsx` does the following on load:

- **Data:** Loads the challenge summaries through `pages/useChallengeSummariesFlow.ts` and restores the session through `pages/useSessionFlow.ts`, which calls `/api/users/auth/me/`. It also builds the avatar catalog once through `useAvatarCatalog` and loads the streak once through `useStreak`.
- **Streak:** `useStreak` runs the `loadStreak` use case (`home/useCases/loadStreak/`) and passes the result to the full header on the home, challenges, leaderboard and profile pages. It reloads whenever the signed-in user or their saved progress changes, cancels stale requests, and falls back to a streak of 0 if loading fails. The challenge and results pages use a compact header that doesn't show the streak.
- **Failures:** If loading summaries or the account fails, the app shows a small inline notice (`components/connectionNotice.tsx`) with a retry button (summary retry calls the hook's `retry`). There's no static-scenario fallback. With no summaries, the home page shows the current month with disabled day cells, an empty leaderboard and an empty recording card.
- **Today's challenge:** `useChallengeSummariesFlow` loads summaries through the `loadChallengeSummaries` gateway and hands selection to `LoadTodayChallengeInteractor` (`home/useCases/loadTodayChallenge/`), using a small inline output boundary that returns the raw `ChallengeSummary` instead of the home page's view model. Through `entities/dailyChallenge.ts`, it currently selects `forgot-password-x3` when it exists (otherwise the first challenge). This is intentional until there are enough challenges to match the real day.

### Home (`home/`)

`useHomeFlow` wires together `loadTodayChallenge` (the same interactor the app shell uses), `browseChallenges` and the shared `useLeaderboardFlow`. It receives the streak from `App` as an argument instead of loading progress a second time.

- **Calendar data:** `browseChallenges` fetches one month from `GET /api/calendar/` through `HomeChallengeGateway` (`home/dataAccessInterface/challengeApi.ts`) and returns one `CalendarEntry` per day (`entities/calendarEntry.ts`). The status and stars on each entry are decided by the server; the frontend only displays them. Months outside 1–12 are rejected before calling the gateway, and a cancelled request presents nothing.
- **Grid layout:** `homeViewModel.ts` builds the Sunday-first grid from the month itself and places each entry by its date, so a short or unsorted response can't put a day in the wrong cell.
- **Clickable days:** A day can be clicked when the server status is `available`, `missed` or `completed` (`isPlayableStatus`). Clicking it opens `/challenges/<slug>`, so learners can play today's challenge, catch up on a missed one or replay one. `upcoming` and empty days are disabled.
- **"Today":** This is `calendarToday()` in `CALENDAR_TIME_ZONE` (America/Toronto), the same time zone the backend uses. The displayed month is derived, not stored: `resolveCalendarMonth` uses the month last chosen with ‹ › (stepped by `shiftMonth`) and otherwise follows `homeReferenceDate`, which returns `calendarToday()`. The Today's Challenge card's date label also uses `calendarToday()`, not the challenge's `challenge_date`.
- **Streak:** `entities/challengeStreak.ts` counts consecutive days with at least one completed challenge (`challenge_days`). Logging in without playing doesn't extend it, and profiles don't store login days.
- **Weekday strip:** `weekdayStrip` shows Monday to Friday of the current week. Each day's bamboo circle shows how many challenges were completed that day, capped at 5. The counts come from the profile's `challenge_day_counts` through the existing streak flow, and `homeViewModel.ts` maps them to `WeekdayStreakDay` entries. Days that haven't happened yet show an empty circle, and past weekdays with no completions show the missed artwork. Signed-out users see past weekdays as missed.
- **Components:** `home/components/` contains `calendarGrid`, `dailyChallengeCard`, `homeDashboard`, `leaderboardCard`, `stars` and `weekdayStrip`.

### Challenge (`challenge/`)

- **Server-owned state:** The `ChallengeSession` entity wraps the latest server `AttemptSnapshot` plus local drafts (`tone` and `nextAction`). The frontend has no conversation tree, answer matching, timing or star logic.
- **Pending and error state:** Held by the use-case interactors, not the entity. Every output update carries the current pending and error flags, which are cleared when a request finishes or is cancelled, and the challenge view model maps them for display. Interactors also ignore duplicate submissions while a request is in flight. Selecting a choice clears the previous choice error; tone and action errors stay visible until the next submission.
- **Use cases:**
  - `startChallenge`: resumes the attempt ID stored per slug in session storage, or starts a new server run. A stored attempt that is still at the tone stage with no recorded tone time is discarded and replaced, so the timer restarts.
  - `submitTone`: sends the tone answer and applies the returned snapshot.
  - `advanceConversation`: handles choosing and submitting a response, continuing, and playing audio back-to-back.
  - `completeChallenge`: sends the action answer and builds the result.
- **Page:** `challengePage.tsx` only handles browser concerns: cancelling requests, scrolling and navigating on completion.
- **Turns and audio:** The page loads each turn's text from its transcript URL. Media URLs resolve from the site root, so opening a nested route directly still works. Both speakers get MP3 controls and visible transcripts. A selected agent response plays before the customer's follow-up, if the browser allows autoplay.
- **Errors:** Retryable attempt failures show inside the page with a retry button. If starting a run returns HTTP 409 for a placeholder, the attempt gateway fetches the public challenge summary. The page displays the title, category and date with a message that the challenge is not implemented.

### Results (`results/`)

- **Saved result:** A completed result is kept in session storage with the attempt ID, challenge summary, server score, required action, completion time and owning account ID (`null` for guests). Reloading the results page reuses it instead of creating a new attempt. A missing or mismatched result shows an unavailable state.
- **Claim status:** `challengeResultSummary.ts` sets the claim status to one of `checking`, `guest`, `saved`, `other-account`, `invalid` or `claimable`.
- **Claiming:** `claimChallengeResult` sends only the attempt ID, which makes claiming idempotent. App-level wiring (`useResultsFlow`) keeps the claim going even if the user navigates away. Guests can sign in or sign up to claim a pending result. Results that belong to another account are never claimed.
- **Status messages:** The page shows saving, saved and retryable failure states. When the session has expired, it prompts the user to log in again.
- **Replays:** A replay creates a new run and attempt, even if it scores lower.

### Catalog (`challengeCatalog/`)

- **Search:** `/challenges` loads all summaries from `GET /api/challenges/`, then submits the name, category, difficulty and date filters together. Matching and ranking happen on the backend.
- **Requests:** Each new request cancels the previous one, and existing result cards stay visible while results refresh. Clear filters only sends a new request if the last search had filters. Retry repeats the last search.
- **Placeholders:** Placeholder challenges from the title backlog appear in the results. Their Play button opens the challenge page, which displays the placeholder message.

### Leaderboard

`/leaderboard` renders immediately for everyone, whether or not the account or challenges have loaded. It reuses `useLeaderboardFlow`, the `loadLeaderboard` use case and `leaderboardCard.tsx` from the home page. It shows the server-ordered top 10, with no pagination. Each row shows the user's avatar beside their username (the default fallback when none is selected), on both this page and the home leaderboard card. It reloads when the user or their saved progress changes.

### Auth, avatars, and profile

- **Auth (`auth/`):** Uses same-origin cookie sessions.
  - **CSRF:** The gateway fetches a fresh CSRF token before every signup, login or logout.
  - **Storage:** Credentials, session IDs and tokens are never written to browser storage.
  - **Form behavior:** Signup checks that the password confirmation matches before submitting. Submitting waits for the initial session check to finish. Field errors from Django appear inline. Pending requests disable the form, and requests are cancelled on unmount.
- **Avatars (`avatar/`):** The backend catalog from `GET /api/avatars/` is the only source of avatar IDs and labels. The frontend keeps no static list. `avatarViewModel.ts` maps IDs to display values, with a bundled fallback image.
- **Profile (`profile/`):**
  - **Display:** Shows the username, email, avatar, total score, number of completed challenges and the best score per challenge.
  - **Editing:** The avatar is the only editable field. `updateAvatar` sends only the avatar ID and updates the session without reloading the page.
  - **Errors and logout:** Loading and logout have separate error states. A successful logout clears the account and the saved result, then opens the login page.
- **Signed-in headers:** Show the user's avatar and link to their profile. Guests see a login link instead. Recordings play without signing in.

### Frontend tests

Tests import gateways, storage, interactors, entities and view models directly. They use fakes plus mocked browser globals and `fetch`, so they need no running server or bundler. The offline-layout suite bundles the app once in memory with Vite and renders it with React's server renderer, in six smoke tests covering route rendering, navigation and leaderboard display and retry. Use-case tests cover server-snapshot transitions, resume behavior, pending guards, result restoration, claim eligibility, calendar browsing and error recovery. The frontend build validates Vite integration separately.

## Backend

Backend apps follow this Clean Architecture layout:

- **`domain/`:** framework-free entities.
- **`useCases/<useCase>/`:** the interactor, input and output data, boundaries and ports.
- **`adapters/`:** Django ORM, filesystem, vector and HTTP code, with a controller and presenter folder for each use case.

`config/container.py` wires the adapters together and creates a fresh presenter for each call. `config/clock.py` provides `AnchoredClock`, the single source of "now" and "today". The container injects it into the challenge and calendar repositories, `BrowseChallenges` and `ManageChallengeRun`, so domain and use-case code never read the system clock or environment directly. Naming rules are in [CONTRIBUTING.md](CONTRIBUTING.md#backend-naming). Dependencies are pinned in `backend/requirements.txt`.

### Apps and use cases

**`challenges/`**
- **`GetChallenge`:** Returns public metadata (5 fields). Never returns the tone, required action or tree. It depends on the `ChallengeRepository` port, and metadata retrieval needs no playable tree and never starts a run.
- **`SearchChallenges`:** Validates filters and passes the strict category, date and difficulty constraints to `ChallengeRepository.list_filtered`, which applies them in the database before hydrating entities, so name matching only processes eligible challenges. Name ranking lives in `domain/challengeSearch.py` and covers exact names, then contiguous substrings, then keywords in any order, then fuzzy full-name matches.
  - **Keywords:** One- and two-character terms are ignored in multi-keyword queries (short whole queries and exact full names still work). Every remaining keyword must match a title word by substring or, for keywords of 5 or more characters, a fuzzy match.
  - **Typo matching:** Keywords of 5 or more characters can match with a `SequenceMatcher` ratio of at least 0.8. A single keyword of 5 or more characters also falls back to a fuzzy full-name match at 0.6 or higher.
  - **Ties:** Ties are broken by newest challenge date, then by name.
  - **Placeholders:** Search includes placeholder rows.
- **`BrowseChallenges`:** Builds the calendar month, with one day per date. Each day gets one of these statuses:
  - `completed`: the user has a best score for that day's challenge, with 0–3 stars.
  - `available`: the day is today and the challenge isn't completed yet.
  - `upcoming`: the challenge is in the future.
  - `missed`: the challenge is in the past with no score.
  - `none`: there's no challenge that day.

  Other details:
  - **Placeholders:** Rows with an empty conversation tree are included. The repository returns them with `playable=False`, so the calendar is populated for demos and the full calendar flow can be tested. They appear as coming soon and can't be played until their package is imported.
  - **Clock:** Today's date comes from the injected `AnchoredClock`. Years outside 1–9999 and months outside 1–12 fail through the output boundary.
  - **Demo date:** The bundled `forgot-password-x3` demo always reports today's date (America/Toronto) and counts as done only on the day it was completed (`challenges/domain/demoChallenge.py`).
  - **Port and adapter:** The `ChallengeCalendarRepository` port and the `ChallengeRecord` it returns live in the shared `challenges/useCases/ports.py`. `DjangoChallengeCalendarRepository` in `challenges/adapters/calendarRepository.py` implements it, reading the month's challenges and the signed-in user's best scores.
  - **HTTP layer:** The controller in `challenges/adapters/browseChallenges/` parses the `year` and `month` query parameters. The presenter owns the JSON body and status, including the 400 responses for missing, non-numeric and out-of-range values.
  - **Wiring:** Like the other challenge views, `calendar_view` builds the use case through `config/container.py` (`build_browse_challenges_use_case()`, which requires the calendar repository) and only dispatches the request and returns the presenter response.
- **`ImportChallengePackage`:** Validates every package in a batch before saving anything. It rejects duplicate names, slugs and dates within a batch, can skip existing slugs, and reports failures as semantic errors. A date already used by another challenge fails at the unique constraint and rolls back the whole batch.
  - **Ports:** `PackageSource`, `PackageArchiveExtractor`, `AudioValidator`, `MediaStore` and `UnitOfWork`.
  - **Callers:** Both the CLI command and the staff admin upload call its controller. `challenges/adapters/importer.py` provides the archive import wrapper.
- **`ValidateChallenges`:** Checks production readiness through `ChallengeValidationGateway`, implemented by `DjangoChallengeValidator`. It runs the database and environment checks first, then the per-challenge checks. The `validate_challenges` command writes each error to stderr and exits with a non-zero code on failure.
- **Supporting modules:** These live in `challenges/adapters/`. `package.py` loads packages, `audio.py` runs FFprobe, `serialization.py` serializes challenges and `validation.py` holds the checks.
- **Commands:** `import_challenges`, `validate_challenges`, `seed_challenge_titles` and `seed_kale_demo` (a shortcut for importing the demo).

**`play/`**
- **`ManageChallengeRun`:** Starts runs, reads snapshots, grades tone and action answers, moves through choices, and completes runs. Its ports are `ChallengeRepository`, `RunRepository`, `AttemptRepository`, `ProfileRepository`, `ToneMatcher`, `AudioDuration` and `UnitOfWork`. On completion, it locks and rechecks the run, then saves the run state, the attempt and the profile best score in one transaction.
  - **Controller validation:** `play/adapters/manageChallengeRun/Controller.py` checks the request body first and builds typed input data (`SubmitToneInputData`, `ChooseResponseInputData`, `SubmitActionInputData`). Non-object bodies, unexpected or malformed fields, missing or non-string answers, choice IDs that aren't one to four ASCII digits, non-empty start and continue bodies, and tone or action answers over 200 characters return 400. Because this runs before the run lookup, a malformed body returns 400 even for a missing run, another user's run or a run at the wrong stage.
  - **Interactor rules:** The interactor only enforces ownership, stage order, available choices, tone matching and completion scoring. A challenge with no conversation tree reports `CHALLENGE_UNAVAILABLE`.
- **`RecordChallengeAttempt`:** Backs the guest-claim endpoint. It works out the attempt from the completed `ChallengeRun` and never trusts metrics sent by the client.
- **Entities:** `Attempt`, `Run`, `StarRules` and `AnswerMatching`.

**`users/`**
- **Use cases:** `GetCurrentUser`, `ListAvatars`, `ViewProfile`, `UpdateProfile`, `SignUp`, `LogIn`, `LogOut`, `ListGroups` and `GetLeaderboard`. Request-bound adapters (`DjangoSessionAccountGateway`, `DjangoAuthenticationGateway` and the CSRF supplier) mean the shared container never holds session identity. Interactors depend only on their gateways and output boundaries; session access, CSRF issuance, avatar lookup, JSON formatting and status mapping stay in adapters.
- **Avatars:** `ListAvatars` depends only on the framework-free catalog and an `AvatarAssetUrlResolver` port. `DjangoAvatarAssetUrlResolver` turns IDs into versioned `/static/users/avatars/<id>.svg` URLs. `GET /api/avatars/` returns the version, default ID, selectable avatars with labels and asset URLs, and a fallback asset, and is public and cacheable for 60 seconds. Sprites live under `users/static/users/avatars/` and are collected with Django static files in production.
- **Leaderboard:** `GetLeaderboard` returns the top 10 by total score, breaking ties by `user_id` (lowest first). An empty leaderboard is still returned as an empty array. Its `LeaderboardRepository` port is implemented by `DjangoLeaderboardRepository`.
- **`users/adapters/views.py`:** Holds the endpoints. `users/views.py` is kept as a compatibility export.
- **Profile updates:** Changes come through as a typed `ProfileChanges` object (`name`, `team`, `avatar`, `email`) containing only the fields sent. Omitting a field preserves it; an empty email or team clears it. `UpdateProfile` checks ownership, validates the email through a port and resolves a unique team slug. It then saves the account and profile in one unit of work under a lock.
- **Profile data:** Profile details cross repository boundaries as framework-free `ProfileData` snapshots (`users/useCases/profileData.py`) that preserve stored totals, score snapshots and challenge days.
- **Validation:** Score rules live on the domain `Profile`. Django model validators wrap the same pure validators.
- **Avatar IDs:** Defined once in the framework-free catalog (`domain/avatar.py`). IDs are permanent, so adding one needs no migration; removing one is a deliberate migration decision.
- **Command:** `seed_local_superuser`.

**`tone/`**
- **Storage:** Stores ConceptNet Numberbatch vectors as word and vector rows. `load_vectors` loads `data/numberbatch-en-19.08.txt.gz` (downloading it if needed) or a file passed with `--file`. If vectors already exist, it skips the load unless you pass `--clear`.
- **Repository:** `DjangoToneVectorRepository` (`tone/adapters/toneVectorRepository.py`) implements the `ToneVectorRepository` port, including `has_vectors()`. It and `encode_vector` are the only code that reads or writes the stored little-endian float32 format; `load_vectors` and the test fixtures use `encode_vector`.
- **Matching:** `play/adapters/vectorToneMatcher.py` receives the repository from `config/container.py` and never imports `tone.models`. It normalizes answers to Numberbatch phrases and prefers an exact phrase match. Otherwise it averages the vectors of the component words, all of which must exist. It then computes cosine similarity against `Challenge.tone`.
- **Errors:** An unknown word is a semantic error. Missing or invalid vectors mean the tone service is unavailable.

### Grading rules

- **Tone star:** Earned when cosine similarity is at least 0.65 (`AnswerMatching.TONE_SIMILARITY_THRESHOLD`, the only place the threshold is defined). The latest graded answer determines the tone star and the retry feedback.
- **Timing star:**
  - **Measuring:** Time runs from when the server creates the run until the agent submits a tone answer, measured before the vectors are checked. The first graded answer locks in the time, even if it's wrong, and retries don't reset it. Answering at or before the end of the opening dialogue's MP3 earns the star. Late answers can still continue.
  - **Leaving the page:** If the learner re-enters the challenge page before the first tone answer is graded, the stored attempt is discarded and a new run starts, so time away from the page doesn't count. After the first graded answer, the page resumes the run with its locked time.
  - **Audio duration:** `FfprobeAudioDuration` reads the duration and caches it by path, modification time and size. FFmpeg is only needed when starting a run or grading the first tone answer; later steps and all run reads use the saved outcome without touching the audio. If the opening audio is unavailable, the server returns 409 before saving.
  - **Saved outcome:** The outcome is stored as `tone_speed_correct` with `tone_time` on `ChallengeRun`. Timing feedback and final scoring both use it, so replacing or deleting a recording later doesn't change past results.
  - **Migration `play.0002`:** Backfills completed runs from their saved score minus the tone and action stars. Unfinished runs that already have a tone time keep the old 10-second rule; runs with no tone answer yet keep a null outcome. Apply migrations before serving requests.
  - **Follow-up:** Measuring and storing clip durations during upload isn't done yet.
- **Action star:** Earned by whole-word matching against the challenge's private `required_action`.
- **Hidden data:** Snapshots only expose the opening turn, the turns already seen and the current choices. They never include future turns, the reference tone or transcript text.

### Backend tests

Run `python manage.py test` from `backend/`. Tests need `ffprobe` (FFmpeg), because package validation probes MP3 audio. Use-case tests run against fake ports, in-memory repositories, recording output boundaries and an injected clock, so they need no Django database, SQLite or loaded vectors.

- **`play/`:** `testManageChallengeRun.py` covers run creation, snapshot restoration, tone grading, guest and owner access, stage guards, the similarity threshold, timing-star persistence, first-attempt elapsed time, persistence and retryable matcher failures. `testChallengeRunController.py` covers payload validation and typed input construction with a fake interactor and presenter. `testDomain.py` covers run, attempt, star and matching invariants; `testAudioDuration.py` and `testTimingMigration.py` cover the audio-duration adapter and the timing migration.
- **`challenges/`:** `BrowseChallenges` is tested with fake boundaries and a fixed clock, and the calendar endpoint is covered through Django's test client. Search, `GetChallenge`, repository filtering and endpoint contracts each have their own test modules alongside the model and domain invariants.
- **`users/`:** Interactor, presenter/controller, domain and endpoint tests cover authentication (CSRF usability, session rotation, request isolation), profiles (progress-field rejection, email privacy, permissions, partial updates, transaction rollback), avatars, signup groups and leaderboard ordering and tie-breaking. Endpoint tests in `users/testScores.py` cover the score-claim HTTP contract.
- **`config/`:** `testClock.py` covers `AnchoredClock`.
- **Shared helpers:** `backend/testsupport/`.

### End-to-end tests

`frontend/e2e/` holds a browser-only Playwright suite that treats the running frontend and backend as a black box. It is local and opt-in, and CI doesn't run it. See [SETUP.md](SETUP.md#browser-end-to-end-checks) for how to run it.

- **Structure:** Journey specs describe user intent, page objects adapt to the rendered accessibility tree, and `prepare.mjs` plus `seed.py` provide deterministic setup through Django and the filesystem.
- **Isolation:** `backend/config/e2e.py` points Django at `backend/.e2e/db.sqlite3` and `backend/.e2e/media`, leaving the tracked challenge source, local database and media untouched. A small checked-in Numberbatch fixture supplies the tone vectors needed for grading.
- **Dates:** One shared date fixture drives the Playwright browser clock and is passed to Django as `BAMBOO_E2E_TODAY`. The composition root builds an `AnchoredClock` from that setting and injects it into the calendar repositories and the challenge-run use case. The clock advances with real elapsed time, so timing stars stay meaningful while the calendar, floating demo date, seeded attempts and saved timestamps agree and don't depend on the real run date.
- **Coverage guard:** `use-case-map.json` and `system/use-case-coverage.spec.ts` fail when a new backend or frontend use case isn't mapped to a journey or a documented exclusion. The Django admin package import and the CLI-only `validate_challenges` command are excluded.

### Routes

| Route | Purpose |
| --- | --- |
| `/`, `/api/health/` | Status JSON |
| `/api/challenges/` | Search and list challenge summaries |
| `/api/challenges/<slug>/` | Public challenge metadata |
| `/api/challenges/<slug>/attempts/` | `POST {}` to start a run |
| `/api/attempts/<uuid>/` (`tone/`, `choices/`, `continue/`, `action/`) | Read and advance a run |
| `/api/calendar/?year=&month=` | Month calendar (see below) |
| `/api/users/<id>/profile/` | Public score and progress |
| `/api/users/<username>/` | Public profile `GET`, owner-only `POST` |
| `/api/users/leaderboard/` | Top 10 by total score (ties broken by `user_id`) |
| `/api/users/me/scores/<slug>/` | Claim a completed guest run |
| `/api/users/groups/` | Groups offered at signup |
| `/api/users/auth/{csrf,signup,login,logout,me}/` | Session authentication |
| `/api/avatars/` | Avatar catalog |
| `/media/` | Transcripts and MP3s (Django serves these only when `DEBUG` is on; nginx serves them in production) |
| `/static/` | Static files, including avatar sprites (collected into the image and served by nginx in production) |
| `/admin/`, `/admin/challenges/challenge/import-package/` | Django admin and staff ZIP import |

### Challenge API

`GET /api/challenges/<slug>/` returns one challenge's summary by its stable slug:

```json
{
  "slug": "forgot-password-x3",
  "name": "Forgot Password x3",
  "challenge_date": "2026-12-03",
  "difficulty": 1,
  "category": "account"
}
```

- **Hidden data:** The tone, required action and conversation tree are never included. They stay on the server and only appear in attempt snapshots or completed-run results.
- **Errors:** Unknown slugs return JSON 404.

### Challenge search API

`GET /api/challenges/?category=<category>&name=<name>&date=<YYYY-MM-DD>&difficulty=<1-5>` returns `{"challenges": [...]}` with the same five summary fields.

- **Filters:** Category, date and difficulty are strict. Name matching and ranking follow the `SearchChallenges` rules above.
- **Parsing:** `challenges/adapters/searchChallenges/Controller.py` parses query dates and integers, and its presenter maps output to JSON and failures to 400. The controller and interactor share one difficulty-validation message.
- **Errors:** Invalid filter values return JSON 400.
- **Category options:** The frontend's category-options comment points to the canonical backend values and labels.

### Calendar API

`GET /api/calendar/?year=2026&month=12` returns `{year, month, days: [...]}`, with one entry per day in date order:

```json
{ "date": "2026-12-03", "status": "available", "stars": null, "playable": true,
  "slug": "forgot-password-x3", "name": "Forgot Password x3", "difficulty": 1, "category": "account" }
```

- **Empty days:** The challenge fields are `null` on days without a challenge.
- **`playable`:** `false` for placeholder challenges that have no conversation tree yet. They show as coming soon and can't be started.
- **Stars:** `stars` is only set (0–3) when the status is `completed`. Guests never see `completed`. The session identifies the user, so no username is sent.
- **Errors:** A missing or non-numeric `year` or `month`, a year outside 1–9999, or a month outside 1–12 returns 400 `{"detail": ...}`. Methods other than `GET` return 405.
- **One per day:** Each challenge has a unique date, so a day never has more than one challenge.
- **Current challenges:** `forgot-password-x3` is dated 2026-12-03 and `charged-twice` is dated 2026-12-02.

### Challenge play API

Challenge play is a server-owned workflow:

1. Starting a run creates it in the `tone` stage.
2. A correct tone answer advances it to `conversation`. An incorrect one keeps it on `tone` for retry, and the first graded attempt's elapsed time is kept for the speed star.
3. Choosing responses updates the conversation history. Continuing after all response choices advances to `action`.
4. Submitting the required action completes the run.

- **Snapshots:** Each successful request returns the current snapshot: the stage, opening, conversation, current choices, and score fields when complete. Snapshots expose transcript and audio URLs but not transcript text or future nodes.
- **Request bodies:** Requests must be JSON objects, including `{}` for start and continue.
- **Status codes:** Invalid input, including tone answers over 200 characters, returns 400. Another account's run returns 403, unknown runs return 404, unavailable choices and stage transitions return 409, unknown tone answers return 422, and unavailable tone vectors return 503.
- **Guests:** Anonymous runs can be played but don't save progress. A guest-completed run can be claimed after login through the score endpoint using only its attempt ID.
- **Completion:** Completing a run created by an authenticated user records the completion time and score in the attempt history and updates the profile's best score in the same transaction as the completed run state. If any write fails, the whole completion rolls back so the run can be retried.

### Session authentication API

Authentication uses Django's built-in `User`, its hashed passwords and the existing one-to-one `UserProfile`. The existing signal creates the profile on signup, and session authentication adds no dependencies. Use same-origin `/api/` URLs through the Vite proxy; `CSRF_TRUSTED_ORIGINS` permits `http://localhost:5173` because proxied browser requests keep that Origin header.

| Method | Path | Request | Success |
| --- | --- | --- | --- |
| GET | `/api/avatars/` | None | `200`, avatar catalog with version, default ID, labels, asset URLs and fallback |
| GET | `/api/users/groups/` | None | `200`, `{"groups": [{"id": 3, "name": "Team Kale"}]}`; an empty list when no groups exist |
| GET | `/api/users/auth/csrf/` | None | `200`, `{"csrfToken": "..."}` and a `csrftoken` cookie |
| POST | `/api/users/auth/signup/` | JSON `username`, `password`, optional `email` and `group_id` | `201`, account and CSRF token; sets session cookie |
| POST | `/api/users/auth/login/` | JSON `username`, `password` | `200`, account and CSRF token; sets session cookie |
| POST | `/api/users/auth/logout/` | No body required | `200`, `{"detail": "Logged out."}`; clears the session, including for an already anonymous client |
| GET | `/api/users/auth/me/` | None | `200`, account and CSRF token |

Account responses look like `{"user": {"id": 7, "username": "ada", "email": "ada@example.com", "avatar": "summer"}, "csrfToken": "..."}`. Passwords and permissions are never included, and all authentication responses disable caching.

- **Signup:** Accepts username, password, optional email and an optional existing group; extra properties can't grant privileges. Email is optional and isn't a unique identifier; login uses the username. Django's username, email, duplicate-username, password and group-existence validation applies. Form failures return 400 `{"errors": {"field": ["message"]}}`.
- **Bad requests:** Malformed JSON, non-object bodies, missing or non-string credentials, and content types other than `application/json` return 400 `{"detail": "..."}`.
- **Credentials:** Invalid credentials and inactive accounts return the same generic 401. Anonymous `/me/` returns 401. Unsupported methods return 405.
- **CSRF:** Every authentication POST, including anonymous signup, login and logout, needs the CSRF cookie and an `X-CSRFToken` header. Fetch `/csrf/` before the first POST. Successful signup or login rotates the secret, so replace your saved token with the returned `csrfToken` before the next POST. Missing or invalid tokens and untrusted origins return Django's standard 403, which may be HTML.
- **Sessions:** Cookies identify the session on later requests, and `/me/` lets the frontend restore its signed-in state after a reload. Authentication doesn't record challenge days; those come from completed attempts.
- **Signup groups:** `UserProfile.group` is an optional foreign key to `auth.Group` (`group_id`). One group can have many profiles through `Group.profiles`. Signup accepts a positive integer `group_id` (or null or omitted for none), checks that it exists and saves the association in the account-creation transaction. Invalid types, non-positive IDs and nonexistent groups return 400. The signup page loads `/api/users/groups/` and shows an optional selector with loading, empty and retryable failure states. The list returns only IDs and names. Django admin exposes the association on user and profile forms and filters by group.

Example browser flow (with Vite and Django running):

```javascript
let { csrfToken } = await fetch('/api/users/auth/csrf/').then((r) => r.json())

const response = await fetch('/api/users/auth/signup/', {
  method: 'POST',
  credentials: 'same-origin',
  headers: {
    'Content-Type': 'application/json',
    'X-CSRFToken': csrfToken,
  },
  body: JSON.stringify({
    username: 'ada',
    password: 'River!Quartz7Maple',
    email: 'ada@example.com',
  }),
})
const result = await response.json()
if (!response.ok) throw new Error(JSON.stringify(result))
csrfToken = result.csrfToken

// Login uses the same POST shape without email, at /api/users/auth/login/.
const currentAccount = await fetch('/api/users/auth/me/').then((r) => r.json())

await fetch('/api/users/auth/logout/', {
  method: 'POST',
  credentials: 'same-origin',
  headers: { 'X-CSRFToken': csrfToken },
})
```

See Django's [authentication documentation](https://docs.djangoproject.com/en/6.1/topics/auth/default/) and [AJAX CSRF guidance](https://docs.djangoproject.com/en/6.1/howto/csrf/) for the underlying session and token behavior.

### Profile API

`GET /api/users/<username>/` returns the public `slug`, `challenge_scores`, `total_score`, `name`, `team`, `avatar`, `challenge_days` and `challenge_day_counts`. The route accepts any Django username, including characters such as `@`.

- **Fields:** `slug` is the username. `name` is the full name, falling back to the username. `team` is the slugified name of the associated group, or an empty string.
- **Challenge days:** `challenge_days` lists each calendar day (in `CALENDAR_TIME_ZONE`) with at least one completed `ChallengeAttempt`, once per day, oldest first. `challenge_day_counts` maps those dates to the number of completed attempts, and feeds the home page's weekday strip. Both are derived from attempts, not stored on the profile.
- **Email:** Never returned by public profile reads or profile-update responses. The owner gets it through `/api/users/auth/me/`.
- **`POST`:** Accepts only `name`, `team`, `avatar` and `email`; an optional `slug` must match the URL. `challenge_scores` and `total_score` are read-only and return 400 when supplied, even with a valid current value. Score writes belong to `RecordChallengeAttempt`. Avatar-only and empty patches work, and an empty email or team clears the field.
- **Errors:** Malformed bodies, unknown fields and invalid types return 400 in the controller before use-case dispatch. Valid patches need a signed-in owner and a valid CSRF token: anonymous requests return 401, another account gets 403, unknown usernames return Django's HTML 404, and unsupported methods return 405.

### Challenge score claim API

`POST /api/users/me/scores/<challenge_slug>/` needs an authenticated session, the CSRF cookie and an `X-CSRFToken` header. The frontend's `results/dataAccessInterface/resultClaimGatewayApi.ts` uses the same fresh-token helper as signup, login and logout. The body holds only the completed run's attempt ID:

```json
{
  "attempt_id": "627e5d91-c343-44ae-b6ab-532b2ed41b8e"
}
```

The endpoint looks up the completed `ChallengeRun` by UUID and challenge slug. It accepts a run owned by the current user or an unclaimed guest run, assigns it to the current user, creates or reuses the matching `ChallengeAttempt`, and updates the best-score summary in one transaction. Client-supplied tone, action, score or timing metrics are never accepted.

Authenticated runs are already recorded by `POST /api/attempts/<uuid>/action/`, so claiming one is idempotent and returns the existing attempt. The claim path is for runs started anonymously, and for guests who sign in after completing one.

Success returns `201` for a new completion or `200` for a repeated claim, with the best-score profile fields and the recorded attempt:

```json
{
  "user_id": 7,
  "username": "ada",
  "avatar": "summer",
  "total_score": 3,
  "completed_challenges": 1,
  "scores": {"forgot-password-x3": 3},
  "attempt": {
    "attempt_id": "627e5d91-c343-44ae-b6ab-532b2ed41b8e",
    "challenge_slug": "forgot-password-x3",
    "score": 3,
    "completed_at": "2026-10-29T01:23:45+00:00"
  }
}
```

- **400:** Malformed JSON, a missing or invalid `attempt_id`, or a content type other than `application/json`, with a `detail` message.
- **401:** Anonymous requests that have a valid CSRF token.
- **404:** Unknown challenge slugs, and incomplete or missing runs.
- **409:** A run already claimed by another account.
- **403:** CSRF or origin failures return Django's standard 403, which may be HTML.
- **405:** Unsupported methods. Responses disable caching.

### Security notes

- **CSRF on POSTs:** Every authentication POST and score claim needs the CSRF cookie plus an `X-CSRFToken` header. Successful signup or login rotates the token, so clients must replace it with the returned `csrfToken`. CSRF and origin failures return Django's standard 403, which may be HTML.
- **No caching:** Auth and score responses disable caching. Account responses never include passwords or permissions.
- **Signup groups:** `UserProfile.group` is an optional foreign key to `auth.Group`, used to group users. It isn't the same as `User.groups` and doesn't grant any permissions. Deleting a group sets the link to null. The group isn't shown anywhere in the frontend.
- **Public profiles:** These never include email. Only the owner sees it, through `/me/`. `challenge_scores`, `total_score` and `challenge_days` are read-only and rejected if sent.
- **Local admin:** `seed_local_superuser` creates `admin` / `admin@example.test` with a password you're prompted for. It requires `DEBUG=True` and never overwrites an existing superuser. In deployed environments, use `createsuperuser` instead.

## Data and persistence

**Database:**
- **Location:** Local development uses SQLite at `backend/db.sqlite3`. Don't edit or commit it.
- **Production:** SQLite, published media and installed challenge source packages live together on the Fly volume mounted at `/data`.
- **Migrations:** These are the source of truth for the schema. When you change a model, run `makemigrations`, then `migrate`, and commit the migration files. In production, the startup script applies them before serving requests.
- **Unique dates:** `challenges/0002` makes challenge dates unique, so resolve any date clashes before migrating.

**Challenge packages** (details in [CHALLENGES.md](CHALLENGES.md)):
- **What's stored where:** SQLite stores metadata and file paths. Transcripts (UTF-8) and MP3s stay as local files.
- **Layout:** Authored packages live in `source_data/challenges/<slug>/`, containing `<slug>.json`, `audio/` and `transcripts/`. Imports publish them to `media/challenges/<slug>/`. Admin uploads also write a source copy.
- **Replacing:** `--replace` keeps the database ID and restores the old files if saving fails.
- **Placeholders:** `seed_challenge_titles` creates metadata-only rows from `challenge_titles.json`. They fill the calendar and All Challenges for demos and testing, but can't be played until their package is imported with `--replace`.
- **Production gate:** `validate_challenges` is read-only. It requires every challenge to have a matching source package and published media that is byte-identical to the source.
- **Backups:** Back up `db.sqlite3`, `media/challenges/` and `source_data/challenges/` together before importing.

**Media:** Generated media isn't committed.

## Conventions

- **Where code goes:** UI and browser code goes in `frontend/`. API routing, validation, business logic, persistence and admin go in `backend/`.
- **API boundary:** Communicate through explicit API boundaries, not shared implementation details.
- **Dependencies:** Add them to `frontend/package.json` or `backend/requirements.txt`.
- **Local files:** Keep virtual environments, SQLite files, `node_modules` and build output out of Git.
- **Keeping this document current:** Update it in the same PR whenever you add a Django app, API boundary, model, port, environment variable or dependency. Also update it when you change frontend routing, state or build behavior, or move a directory. Call out architecture changes in the PR.
# bam-_boo_! 🎋

![React](https://img.shields.io/badge/React-%2320232a.svg?style=for-the-badge&logo=react&logoColor=%2361DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&logo=typescript&logoColor=fff)
![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-%2338B2AC.svg?style=for-the-badge&logo=tailwind-css&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=fff)
![Django](https://img.shields.io/badge/Django-%23092E20.svg?style=for-the-badge&logo=django&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-%2307405e.svg?style=for-the-badge&logo=sqlite&logoColor=white)

**bam-_boo_!** is an interactive self-training application that helps contact centre agents master the balance between speed and quality through simulated customer interactions.

## The Problem

Contact centres must answer a crucial question: how fast should agents close calls? Resolving calls quickly can come at the cost of quality, while spending too long on a call comes at the cost of efficiency. We at **team kale** realized that an easy way to find the balance is to quickly identify the customer's tone, so the rest of the effort can go toward finding a solution. However, most current training is disconnected from real calls, relying on slide decks, e-learning modules, or occasional coaching sessions. Agents rarely get a safe, repeatable way to practice reading a customer's tone and choosing the right response under time pressure.

**bam-_boo_!** turns that practice into something an agent can do in a couple of minutes a day. Each challenge plays a simulated customer interaction, asks the agent to recognize the customer's tone (under timed conditions), and then walks them through a branching conversation where their choices affect the outcome. At the end, agents get immediate feedback in the form of a simple star score for tone recognition, speed, and decision-making. Daily streaks and short challenges keep agents coming back, leading to faster resolutions and improved customer satisfaction.

## Built by 🥬 team **kale**

Partnered with [**Genesys**](https://www.genesys.com/) for the [Focus in Technology Leadership](https://www.technologyleadershipinitiative.com/) as part of [CSC207H1](https://artsci.calendar.utoronto.ca/course/csc207h1) Fall 2026.

Each of us owned one use case from the Django backend through to the React frontend, and also contributed across the rest of the app.

### 👍 [Kenny Zheng](https://github.com/PyneKoyne)
- **Role:** core challenge system, backend API endpoints
- **Owned end to end:** play a challenge, from the slug-based challenge API to the frontend flow
- **Also:** validated admin imports, profile avatars, tone-before-advancing, test-suite alignment with clean architecture

### 🧋 [Angela Zheng](https://github.com/angelayzheng) 
- **Role (Project Manager):** frontend setup, CI, authentication, tone scoring with cosine similarity, leaderboard
- **Owned end to end:** search and filter challenges, from backend search to the All Challenges page
- **Also:** leaderboard page, user avatars, Fly.io and Cloudflare deployment

### 🐼 [Angelina Jiang](https://github.com/AngelsandDevsLOL)
- **Role:** user endpoints, semantic embeddings behind tone scoring
- **Owned end to end:** log in, sign up and log out, from backend use cases to the frontend auth screens
- **Also:** backend clean-architecture structure, tone-vector loading, leaderboard use case

### 🦋 [Laavanya Sahay](https://github.com/laavanya-sahay)
- **Role:** agent-facing UI, redesigned homepage, challenge runthrough, monthly calendar
- **Owned end to end:** browse challenges and the calendar, from the calendar endpoint to daily streaks and opening a day's challenge
- **Also:** session restore and connection notice split from the app shell, tone-vector repository adapter, condensed README and docs

### 🎧 [Eqraa Khan](https://github.com/Eqraa-Khan)
- **Role:** challenge content and tooling, charged-twice challenge package
- **Owned end to end:** record a challenge attempt, from backend run and attempt validation to restarting unsubmitted tone attempts on the frontend
- **Also:** demo audio normalization, challenge-title seeding, clean-architecture moves for imports, tree validation and signup groups

Our honourable VAs: Kenny, Angelina, and Kenny's friend from Waterloo.

## Test the App: User Guide

**Meet Marco**, a new contact centre agent with a few minutes between calls. Follow along with Marco to test the app and see what a session looks like.

### Getting started

1. **Open the app.** Open the hosted **bam-*boo***! app in your browser: https://bam-boo.uoftexplorer.ca/. Alternatively, for local hosting, follow the [setup instructions](docs/SETUP.md).
2. **Sign up.** Create a new account on the profile page.

### Marco's session

3. **Open the calendar.** The home screen shows your daily challenge and your streak of consecutive days with a completed challenge. Explore the different sections, such as the monthly calendar, this week's bamboo strip and the leaderboard. The weekday bamboo strip shows how many challenges you completed on each day of the current Monday-to-Friday week, up to five stalks per day.
4. **Start a challenge.** Pick today's challenge (or any available challenge on the calendar) to begin a simulated customer interaction. Select **Start Today's Challenge** to open the **Forgot Password x3** demo.
5. **Listen to the customer.** Play the customer's audio clip. A transcript is available alongside it. While the customer is talking, try to enter a word for their tone as quickly as you can. This earns your **speed** star.
6. **Recognize the tone.** Decide how the customer is feeling (for example, frustrated, anxious, or neutral). This earns your **tone recognition** star. Note that you cannot move forward with the challenge until you enter the correct answer.
7. **Respond.** Work through the branching conversation by choosing how to reply at each step. Well-judged choices make it easier to gauge next steps.
8. **Choose Next Steps.** Once the conversation is complete, write the action you need to take to help the customer, then submit your final action. This earns your **decision-making** star.
9. **See your results.** The results screen shows your stars for tone, speed, and decision-making. It also updates your streak and leaderboard position, and your score is saved to your profile.

### After the session

10. **Check the leaderboard.** See where you stand against other users!
11. **Browse all challenges.** Visit the "All Challenges" page to browse and filter through sample challenges. Note that the only two challenges with implemented content are "Forgot Password x3" and "Charged Twice".

> **Note:** The "today's challenge" box on the home screen is always wired to the **Forgot Password x3** challenge, and that challenge is always dated today. This is intentional: there aren't yet enough challenges for one per day, and it lets you see the streak logic in action. Complete it today to start a streak, then play it again on later days to extend it. Other challenges are available from the calendar.

## System Architecture

bam-_boo_! is a single-page React app backed by a Django JSON API.

```mermaid
flowchart LR
    Browser["Browser<br/>React + TypeScript + Tailwind"] -->|"/api/, /media/<br/>(Vite proxy in dev)"| Django["Django backend"]
    Django --> DB[("SQLite<br/>challenges, trees, users,<br/>attempts, scores, embeddings")]
    Django --> Media[["Local media files<br/>audio + transcripts"]]
```

- **Frontend:** React, TypeScript, Vite, and Tailwind CSS. It loads challenges from the API and guides agents through tone recognition, branching conversations, and results. In development, Vite proxies `/api/` and `/media/` requests to Django. The home screen's today's-challenge box is intentionally pinned to the forgot-password challenge for now (see the note in the User Guide).
- **Backend:** Django, split into apps by responsibility, stores everything in SQLite. `challenges` holds the catalogue, conversation trees, and imports; `play` records challenge runs, attempts, and timing; `users` handles auth, profiles, avatars, scores, and the leaderboard; and `tone` stores word embeddings.
- **Media:** Audio recordings and transcripts stay as local files, served separately from the database.
- **Tone and word embeddings:** The `tone` app stores word embeddings in the database. Cosine similarity between embeddings is used to check whether the tone word an agent enters is close enough to the challenge's true tone.

See [ARCHITECTURE.md](docs/ARCHITECTURE.md) for service boundaries and [CHALLENGES.md](docs/CHALLENGES.md) for challenge authoring and imports.

## Code Architecture

```text
backend/
  challenges/       Challenge catalogue, package imports, validation, and admin
  play/             Challenge runs, attempt recording, and timing
  tone/             Word embedding storage and import command
  users/            Auth, profiles, avatars, scores, and leaderboard API
  config/           Django settings, composition root, clock, and URL configuration
  testsupport/      Shared backend test helpers
  testArchitecture.py  Backend layer-dependency checks
  media/            Local imported audio and transcripts (not committed)
  db.sqlite3        Local SQLite database (not committed)
  manage.py         Django command-line entry point
  pyproject.toml    Python tooling configuration
  requirements.txt  Python dependencies
deploy/
  nginx.conf        Production nginx configuration
  start.sh          Production container startup script
docs/
  ARCHITECTURE.md   System design and service boundaries
  CHALLENGES.md     Challenge package format and import workflow
  CONTRIBUTING.md   Development guidelines
  DEPLOYMENT.md     Fly.io and Cloudflare deployment
  SETUP.md          Local development setup
frontend/
  e2e/              Playwright browser journeys, page adapters, and fixtures
  public/           Static assets served as-is
  src/
    entities/              Core domain types
    dataAccessInterface/   Shared HTTP and CSRF client (httpClient.ts)
    viewModels/            State shaped for the UI
    auth/ avatar/ challenge/ challengeCatalog/
    home/ profile/ results/   Feature slices: use cases, boundaries/ (gateway interfaces), gateways
    components/            Shared UI components and audio player
    pages/                 Screen-level React components
    assets/                Images, SVGs, streak artwork, and the bundled avatar fallback
    main.tsx               Entry point that mounts the app
    app.tsx                Application shell
    routes.ts              Route parsing helpers
  tests/            Entity, use case, gateway, and view model tests
  package.json      npm scripts and dependencies
  playwright.config.ts  Playwright browser-test configuration
  vite.config.ts    Vite and Tailwind configuration
scripts/
  normalize_audio.py  Normalizes bundled demo recordings
Dockerfile          Production image (frontend build, Django, nginx)
fly.toml            Fly.io app configuration
```

## Development

To run bam-_boo_! locally, follow [SETUP.md](docs/SETUP.md). It covers the prerequisites (Node 24 & Python 3.14+), seeding the demo data, importing challenges and loading tone vectors. Read [CONTRIBUTING.md](docs/CONTRIBUTING.md) for naming, commit and pull request guidelines, and enable the pre-commit hook with `git config --local core.hooksPath .githooks`.

## Deployment

See [DEPLOYMENT.md](docs/DEPLOYMENT.md) to set up Fly.io, automatic deploys from `main`, and a Cloudflare custom domain.
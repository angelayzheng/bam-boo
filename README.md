# bam-_boo_! 🎋

![React](https://img.shields.io/badge/React-%2320232a.svg?logo=react&logoColor=%2361DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=fff)
![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-%2338B2AC.svg?logo=tailwind-css&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=fff)
![Django](https://img.shields.io/badge/Django-%23092E20.svg?logo=django&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-%2307405e.svg?logo=sqlite&logoColor=white)

**bam-_boo_!** is an interactive self-training application that helps contact centre agents master the balance between speed and quality through simulated customer interactions.

At the end of each challenge, agents receive immediate feedback with a simple star-based scoring system, with stars for tone recognition, speed, and decision-making.

With **bam-_boo_!**, training turns into something agents can actually do in a couple of minutes every day. Features like daily streaks and quick challenges keep them engaged while helping them continuously refine their skills, leading to faster resolutions and improved customer satisfaction.

## Built by 🥬 team **kale**

Partnered with [**Genesys**](https://www.genesys.com/) for the [Focus in Technology Leadership](https://www.technologyleadershipinitiative.com/) as part of [CSC207H1](https://artsci.calendar.utoronto.ca/course/csc207h1) Fall 2026.

- 👍 [**K**enny Zheng](https://github.com/PyneKoyne)
- 🧋 [**A**ngela Zheng](https://github.com/angelayzheng)
- 🐼 [**A**ngelina Jiang](https://github.com/AngelsandDevsLOL)
- 🦋 [**L**aavanya Sahay](https://github.com/laavanya-sahay)
- 🎧 [**E**qraa Khan](https://github.com/Eqraa-Khan)

## Development

See [SETUP.md](docs/SETUP.md) and [CONTRIBUTING.md](docs/CONTRIBUTING.md) for development guidelines.

## Deployment

See [DEPLOYMENT.md](docs/DEPLOYMENT.md) to set up Fly.io, automatic deploys from `main`, and a Cloudflare custom domain.

## Architecture

The React and TypeScript frontend uses Vite and Tailwind CSS. It loads challenges from Django's JSON API and guides agents through tone recognition, branching conversations, and results. During development, Vite proxies `/api/` and `/media/` requests to Django.

The Django backend stores challenges, conversation trees, user profiles, scores, and word embeddings in SQLite. Audio recordings and transcripts remain local media files served separately from the database. See [ARCHITECTURE.md](docs/ARCHITECTURE.md) for service boundaries and [CHALLENGES.md](docs/CHALLENGES.md) for challenge authoring and imports.

```text
backend/
  challenges/       Challenge models, API, imports, adapters, domain, and source packages
  config/           Django settings, composition root, clock, and URL configuration
  play/             Challenge runs, tone/action grading, and attempt recording
  tone/             Word embedding storage and import command
  users/            Accounts, profiles, avatars, scores, and leaderboard API
  testsupport/      Shared backend test helpers
  media/            Local imported audio and transcripts (not committed)
  db.sqlite3        Local SQLite database (not committed)
  manage.py         Django command-line entry point
  requirements.txt  Python dependencies
docs/
  ARCHITECTURE.md   System design and service boundaries
  CONTRIBUTING.md   Development guidelines
  CHALLENGES.md     Challenge package format and import workflow
  DEPLOYMENT.md     Fly.io and production deployment
  SETUP.md          Local development setup
frontend/
  e2e/              Playwright browser journeys, page adapters, and fixtures
  src/
    auth/           Session and authentication slice
    avatar/         Avatar catalog slice
    challenge/      Challenge run components and use cases
    challengeCatalog/ Challenge search and catalog slice
    components/     Shared UI components (header, avatar, icons, notice)
    entities/       Framework-free state and domain rules
    home/           Home, calendar, streak, and leaderboard slices
    pages/          Route controllers and composition hooks
    profile/        Profile and avatar picker slice
    results/        Results and score-claim slices
    viewModels/     Shared view-model formatters
    app.tsx         Application shell and routing
    routes.ts       Route parsing helpers
  tests/            Node unit and integration tests
  package.json      npm scripts and dependencies
  playwright.config.ts Playwright browser-test configuration
  vite.config.ts    Vite and Tailwind configuration
```

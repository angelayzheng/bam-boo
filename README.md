# bam-_boo_! 🎋

![React](https://img.shields.io/badge/React-%2320232a.svg?logo=react&logoColor=%2361DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=fff)
![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-%2338B2AC.svg?logo=tailwind-css&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=fff)
![Django](https://img.shields.io/badge/Django-%23092E20.svg?logo=django&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-%2307405e.svg?logo=sqlite&logoColor=white)

**bam-_boo_!** is an interactive self-training application that helps contact centre agents master the balance between speed and quality through simulated customer interactions.

## The Problem

Contact centre agents are measured on two goals that pull against each other: resolving calls quickly (handle time) and leaving customers satisfied (quality). Most training for this balance is long, passive, and disconnected from real calls, such as slide decks, e-learning modules, or occasional coaching sessions. Agents rarely get a safe, repeatable way to practice reading a customer's tone and choosing the right response under time pressure.

**bam-_boo_!** turns that practice into something an agent can do in a couple of minutes a day. Each challenge plays a simulated customer interaction, asks the agent to recognize the customer's tone, and then walks them through a branching conversation where their choices affect the outcome. At the end, agents get immediate feedback as a simple star score for tone recognition, speed, and decision-making. Daily streaks and short challenges keep agents coming back, leading to faster resolutions and improved customer satisfaction.

## Built by 🥬 team **kale**

Partnered with [**Genesys**](https://www.genesys.com/) for the [Focus in Technology Leadership](https://www.technologyleadershipinitiative.com/) as part of [CSC207H1](https://artsci.calendar.utoronto.ca/course/csc207h1) Fall 2026.

- 👍 [**K**enny Zheng](https://github.com/PyneKoyne): Built the core challenge system: the slug-based challenge API, validated admin imports, and the frontend challenge flow and results. Also added profile avatars and the tone-before-advancing step, and filled test coverage gaps.
- 🧋 [**A**ngela Zheng](https://github.com/angelayzheng): Set up the frontend, CI, and pre-commit hooks, then built user authentication, tone scoring with cosine similarity, challenge search and filtering, and the leaderboard on top of database-backed challenges.
- 🐼 [**A**ngelina Jiang](https://github.com/AngelsandDevsLOL): Added the semantic embeddings behind tone scoring and built the user endpoints. Also set up the backend structure for clean architecture and moved login, logout, and signup onto it.
- 🦋 [**L**aavanya Sahay](https://github.com/laavanya-sahay): Built the agent-facing experience: the redesigned homepage and challenge runthrough, the monthly calendar, and daily streaks in the header. Also renamed files and modules to camelCase across the codebase.
- 🎧 [**E**qraa Khan](https://github.com/Eqraa-Khan): Owned challenge content and imports: wrote the charged-twice challenge package, normalized the demo audio, and moved package imports and validation to clean architecture. Also seeded the catalogue with challenge titles.

## User Guide

**Meet Sam**, a new contact centre agent with a few minutes between calls. Here is what a session looks like:

1. **Open the calendar.** The home screen shows your daily challenge and your current streak. Complete one each day to keep the streak alive.
2. **Start a challenge.** Pick today's challenge (or any available challenge on the calendar) to begin a simulated customer interaction.
3. **Listen to the customer.** Play the customer's audio clip. A transcript is available alongside it.
4. **Recognize the tone.** Decide how the customer is feeling (for example, frustrated, anxious, or neutral). This earns your **tone recognition** star.
5. **Respond.** Work through the branching conversation by choosing how to reply at each step. Faster, well-judged choices earn the **speed** and **decision-making** stars.
6. **See your results.** The results screen shows your stars for tone, speed, and decisions, and updates your streak and leaderboard position.

> **Note:** The "today's challenge" box on the home screen is currently permanently wired to the "forgot password" challenge (set for Dec 3). This is intentional: there aren't yet enough challenges to wire it to the real current day. Other challenges are available from the calendar.

## Quick Start

**Prerequisites:** Git, Node.js 24 with npm, Python 3.14+, and [FFmpeg](https://ffmpeg.org/) (needed to import challenges and to time runs). On Windows, use WSL for everything below.

```bash
# macOS: brew install ffmpeg
# Debian/Ubuntu/WSL: sudo apt update && sudo apt install ffmpeg
ffmpeg -version && ffprobe -version
```

Run these from the repository root:

```bash
# 1. Frontend dependencies
cd frontend && npm ci && cd ..

# 2. Backend environment and database
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.txt
backend/.venv/bin/python backend/manage.py migrate

# 3. Local admin account (prompts for a password; username is `admin`)
backend/.venv/bin/python backend/manage.py seed_local_superuser

# 4. Challenges: the forgot-password demo, every authored package, then "coming soon" placeholders
backend/.venv/bin/python backend/manage.py seed_kale_demo
backend/.venv/bin/python backend/manage.py import_challenges
backend/.venv/bin/python backend/manage.py seed_challenge_titles

# 5. Word embeddings for tone scoring (ConceptNet Numberbatch; a large download, takes a few minutes)
backend/.venv/bin/python backend/manage.py load_vectors
```

Then start each server in its own terminal:

```bash
backend/.venv/bin/python backend/manage.py runserver   # Django on http://127.0.0.1:8000
cd frontend && npm run dev                              # Vite on http://localhost:5173
```

Open http://localhost:5173 and sign in as `admin`. Vite proxies `/api/` and `/media/` to Django. If the backend seems down, check http://127.0.0.1:8000/api/health/.

**Running tests**

```bash
bash .githooks/pre-commit   # same checks as CI: both test suites, Django checks, formatting, lint, and build
```

To have these checks run automatically before every commit, run `git config --local core.hooksPath .githooks` once.

See [SETUP.md](docs/SETUP.md) for the full setup guide, troubleshooting, and resetting the database. See [CONTRIBUTING.md](docs/CONTRIBUTING.md) for development guidelines.

## Deployment

See [DEPLOYMENT.md](docs/DEPLOYMENT.md) to set up Fly.io, automatic deploys from `main`, and a Cloudflare custom domain.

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

The repo is split into a frontend and backend, with the backend organized by Django app (feature) and the frontend following clean architecture (entities, per-feature use cases, gateway interfaces, view models, and UI).

```text
backend/
  challenges/       Challenge catalogue, package imports, validation, and admin
  play/             Challenge runs, attempt recording, and timing
  tone/             Word embedding storage and import command
  users/            Auth, profiles, avatars, scores, and leaderboard API
  config/           Django settings and URL configuration
  media/            Local imported audio and transcripts (not committed)
  db.sqlite3        Local SQLite database (not committed)
  manage.py         Django command-line entry point
  pyproject.toml    Python tooling configuration
  requirements.txt  Python dependencies
data/
  sample-scenario.json  Legacy prototype fixture
docs/
  API_ENDPOINTS.md  Backend API reference
  ARCHITECTURE.md   System design and service boundaries
  CHALLENGES.md     Challenge package format and import workflow
  CONTRIBUTING.md   Development guidelines
  DEPLOYMENT.md     Fly.io and Cloudflare deployment
  SETUP.md          Local development setup
  CLEAN_ARCHITECTURE_MIGRATION_PLAN_*.md  Backend and frontend migration plans
frontend/
  public/           Static assets served as-is
  src/
    entities/              Core domain types
    dataAccessInterface/   Gateway interfaces the use cases depend on
    viewModels/            State shaped for the UI
    auth/ avatar/ challenge/ challengeCatalog/
    home/ profile/ results/   Feature use cases and gateways
    components/            Shared UI components and audio player
    pages/                 Screen-level React components
    routes.ts              App routing
  tests/            Entity, use case, gateway, and view model tests
  package.json      npm scripts and dependencies
scripts/
  normalize_audio.py  Normalizes bundled demo recordings
Dockerfile          Production image (frontend build, Django, nginx)
fly.toml            Fly.io app configuration
```

**Conventions:** Files and folders use camelCase throughout, with PascalCase reserved for specific use cases such as class-style names (e.g. `BrowseChallengesInteractor`).
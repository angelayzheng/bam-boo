# Setup

## Before you start

Install Git, Node.js 24 with npm, Python 3.14 or newer, and FFmpeg. Run all commands from the repository root unless noted otherwise.

**On Windows, use WSL.** Install every tool inside WSL, and use WSL Bash for setup, development and commits. Keep a single Python environment at `backend/.venv`.

### FFmpeg

FFmpeg is a system package, separate from `backend/requirements.txt`. It's needed to:

- Run the audio normalizer.
- Import challenges. `ffprobe` checks that every MP3 is playable before publishing.
- Start a run or grade its first tone answer. The timing star is based on how long the opening dialogue is.

Viewing saved runs and later stages don't touch audio.

```bash
brew install ffmpeg                          # macOS
sudo apt update && sudo apt install ffmpeg   # Debian/Ubuntu/WSL
ffmpeg -version && ffprobe -version          # confirm
```

## First-time setup

```bash
git clone <repository-url> && cd bam-boo

# Frontend dependencies (includes Tailwind)
(cd frontend && npm ci)

# Backend environment and database
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.txt
backend/.venv/bin/python backend/manage.py migrate

# Local admin account (prompts for a password)
backend/.venv/bin/python backend/manage.py seed_local_superuser

# Challenges: the demo, every authored package, then the "coming soon" backlog
backend/.venv/bin/python backend/manage.py seed_kale_demo
backend/.venv/bin/python backend/manage.py import_challenges
backend/.venv/bin/python backend/manage.py seed_challenge_titles

# Word vectors for tone scoring (large download, takes a few minutes)
backend/.venv/bin/python backend/manage.py load_vectors

# Pre-commit checks (once per clone)
git config --local core.hooksPath .githooks
```

The virtual environment, SQLite database and build output stay local and aren't committed.

### What the setup commands do

- **`seed_local_superuser`** creates `admin` / `admin@example.test` in your local database. Use it on the frontend login page or at http://127.0.0.1:8000/admin/.
  - **Password:** Enter one when prompted, twice (input is hidden). It has to pass Django's validators, and there's no default. A blank, mismatched or invalid password stops the command; just run it again.
  - **Reruns:** Running it again leaves an existing active superuser's password, email and progress unchanged. If `admin` already belongs to a regular or inactive account, the command stops; rename that account first.
  - **Scope:** It requires `DEBUG=True` and is for local development only. For deployed environments, use `createsuperuser`.
  - **Change the password:** Run `backend/.venv/bin/python backend/manage.py changepassword admin`.
- **`seed_kale_demo`** imports the bundled `forgot-password-x3` demo. If you edit the demo package, rerun it with `--force`.
- **`import_challenges`** imports every authored package under `backend/challenges/source_data/challenges/`, including `charged-twice`. See [CHALLENGES.md](CHALLENGES.md).
- **`seed_challenge_titles`** creates metadata-only placeholder rows from `challenge_titles.json`, each on the `challenge_date` fixed in its entry (there's no `--start-date` option). They fill the calendar and All Challenges as "coming soon" but can't be played.
  - **Preview:** Use `--dry-run` to see what it would create.
  - **Reruns:** Running it again skips existing slugs without updating them.
  - **Publishing one:** When its package is ready, import it with `import_challenges <slug> --replace` and keep the seeded name and date. A plain import skips the existing slug. Then run `validate_challenges`.
- **`load_vectors`** downloads `numberbatch-en-19.08.txt.gz` into the repository-root `data/` folder if it's missing. Git ignores this file, and tone grading reads the vectors from `backend/db.sqlite3`, so you can delete the download after loading. If any vectors are already loaded, it skips the download and the load.
  - **Replace existing vectors:** Pass `--clear`.
  - **Use a local file:** Pass `--file /path/to/numberbatch-en-19.08.txt.gz`. Combine it with `--clear` if vectors are already loaded.
- **The pre-commit hook** runs the same frontend and backend checks as CI before each commit, including on unstaged changes. A failed check blocks the commit. It doesn't stage files or fix formatting.

## Run the app

```bash
backend/.venv/bin/python backend/manage.py runserver   # terminal 1: Django on http://127.0.0.1:8000
cd frontend && npm run dev                              # terminal 2: Vite on http://localhost:5173
```

Open http://localhost:5173. If the backend seems down, check http://127.0.0.1:8000/api/health/.

## Check your changes

```bash
bash .githooks/pre-commit   # both test suites, Django and migration checks, Black, Prettier, lint, production build
```

To fix formatting:

```bash
backend/.venv/bin/python -m black backend
(cd frontend && npm run format)
```

## Updating an existing clone

After pulling model changes, run `backend/.venv/bin/python backend/manage.py migrate` before you restart Django. For example, the timing-star migration backfills a saved outcome for existing runs. It doesn't read any audio or change any scores.

## Admin and database

- **Database file:** `backend/db.sqlite3`.
- **Django admin:** At http://127.0.0.1:8000/admin/, with Django running. To add your own superuser, run `backend/.venv/bin/python backend/manage.py createsuperuser`.
- **SQL shell:** `backend/.venv/bin/python backend/manage.py dbshell`.
- **Attempts:** Every completion is stored, with its completion time and the time the server received it. See them under **Users → Challenge attempts**. Profiles store the best score per challenge (0–3 stars) and total star points. The frontend shows only best scores.
- **Signup groups:** Create these under **Authentication and Authorization → Groups**, and signup lists them automatically. Choosing a group is optional, and the group isn't shown anywhere else in the frontend.

### Reset the local database

This permanently deletes all local users, progress, groups, challenge records and word vectors. Stop Django, close anything else using SQLite, and copy `backend/db.sqlite3` somewhere first if you want a backup. Keep the migration files.

```bash
rm -f backend/db.sqlite3 backend/db.sqlite3-journal backend/db.sqlite3-wal backend/db.sqlite3-shm

backend/.venv/bin/python backend/manage.py migrate
backend/.venv/bin/python backend/manage.py seed_local_superuser
backend/.venv/bin/python backend/manage.py seed_kale_demo
backend/.venv/bin/python backend/manage.py import_challenges
backend/.venv/bin/python backend/manage.py seed_challenge_titles
backend/.venv/bin/python backend/manage.py load_vectors
```

- **Admin password:** Choose a new one when `seed_local_superuser` prompts you.
- **What survives:** Challenge media and source packages stay on disk. Imports still need FFmpeg; reimport any extra challenges you need.
- **Vectors:** Reloading reuses the downloaded vector file if it's still there, and downloads a fresh copy if not.
- **Afterwards:** Recreate any groups or extra accounts, restart Django (see [Run the app](#run-the-app)), and sign in again.

## Editor

For VS Code on Windows, run `code .` from WSL. Then select `backend/.venv/bin/python` as the interpreter and install the recommended extensions. Format-on-save is already configured.

Activating the environment (`source backend/.venv/bin/activate`) is optional, because the commands above call the interpreter directly. The hook uses `backend/.venv/bin/python` too; set `BACKEND_PYTHON` to an absolute path only if you need a different one.

## Troubleshooting

- **Changes don't appear in the browser:** Restart Vite and refresh. If backend changes don't show up, restart Django. Vite polls for file changes, so edits in mounted Windows folders are picked up.
- **Python can't create the environment:** Install the venv package for your Python version. Or, with uv, run `uv venv --python python3 --seed backend/.venv` and then install the requirements.
- **Switching from Windows Python:** Recreate `backend/.venv` inside WSL. A Windows environment won't work there.
- **Missing frontend tools:** From WSL, run `cd frontend && npm ci --include=dev --bin-links=true`. This also replaces packages installed by Windows npm.
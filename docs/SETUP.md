# Setup

## Before you start

Install Git, Node.js 24 with npm, Python 3.14 or newer, and FFmpeg. Run all commands from the repository root unless noted otherwise.

**On Windows, WSL is recommended.** WSL lets you use the same Bash commands as Linux and matches the Linux environment used by CI. Native Windows development uses the PowerShell commands below. Install Git, Node.js, Python, and FFmpeg in the environment where you’ll run the app. Use a separate checkout for each environment so the Python virtual environment and npm dependencies stay platform-specific.

### FFmpeg

The FFmpeg package provides two tools for challenge audio.

- **Playing challenges locally.** The backend uses `ffprobe` to verify that MP3s are playable when importing challenges and to measure the opening recording for the timing star.
- **Authoring new challenges.** The audio normalization script uses `ffmpeg` to set recordings to a consistent loudness. See the [challenge authoring guide](CHALLENGES.md).

```bash
brew install ffmpeg                         # macOS
sudo apt update && sudo apt install ffmpeg  # Debian/Ubuntu/WSL
ffmpeg -version && ffprobe -version         # confirm
```

**Windows PowerShell (x64, with WinGet)**

```powershell
winget install --id Gyan.FFmpeg --exact
```

Open a new PowerShell window and run `ffmpeg -version` and `ffprobe -version` to verify both tools are on your PATH. [WinGet package manifest](https://github.com/microsoft/winget-pkgs/tree/master/manifests/g/Gyan/FFmpeg)

## First-time setup

**Bash (macOS, Linux, WSL)**

```bash
git clone "<repository-url>" bam-boo
cd bam-boo

# Frontend dependencies (includes Tailwind)
(cd frontend && npm ci)

# Backend environment and database
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.txt
backend/.venv/bin/python backend/manage.py migrate

# Local admin account (prompts for a password)
backend/.venv/bin/python backend/manage.py seed_local_superuser

# Playable challenges (requires ffprobe)
backend/.venv/bin/python backend/manage.py seed_kale_demo
backend/.venv/bin/python backend/manage.py import_challenges

# Catalog placeholders
backend/.venv/bin/python backend/manage.py seed_challenge_titles

# Word vectors for tone scoring (large download, takes a few minutes)
backend/.venv/bin/python backend/manage.py load_vectors

# Pre-commit checks (once per clone)
git config --local core.hooksPath .githooks
```

**Windows PowerShell**

```powershell
git clone "<repository-url>" bam-boo
Set-Location bam-boo

# Frontend dependencies (includes Tailwind)
Push-Location frontend
npm.cmd ci
Pop-Location

# Backend environment and database
py -3.14 -m venv backend/.venv
./backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
./backend/.venv/Scripts/python.exe backend/manage.py migrate

# Local admin account (prompts for a password)
./backend/.venv/Scripts/python.exe backend/manage.py seed_local_superuser

# Playable challenges (requires ffprobe)
./backend/.venv/Scripts/python.exe backend/manage.py seed_kale_demo
./backend/.venv/Scripts/python.exe backend/manage.py import_challenges

# Catalog placeholders
./backend/.venv/Scripts/python.exe backend/manage.py seed_challenge_titles

# Word vectors for tone scoring (large download, takes a few minutes)
./backend/.venv/Scripts/python.exe backend/manage.py load_vectors

# Pre-commit checks (with Git for Windows)
$env:BACKEND_PYTHON = (Resolve-Path ./backend/.venv/Scripts/python.exe).Path
git config --local core.hooksPath .githooks
```

For future PowerShell sessions, set `BACKEND_PYTHON` again before committing so the Bash hook uses your Windows virtual environment.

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

**Bash**

```bash
backend/.venv/bin/python backend/manage.py runserver   # terminal 1: Django on http://127.0.0.1:8000
cd frontend && npm run dev                             # terminal 2: Vite on http://localhost:5173
```

**Windows PowerShell** (run each block from the repository root in its own terminal)

```powershell
./backend/.venv/Scripts/python.exe backend/manage.py runserver
```

```powershell
Set-Location frontend
npm.cmd run dev
```

Open http://localhost:5173. If the backend seems down, check http://127.0.0.1:8000/api/health/.

## Check your changes

```bash
bash .githooks/pre-commit   # both test suites, Django and migration checks, Black, Prettier, lint, production build
```

From PowerShell, run the same checks directly. Run the backend tests from inside `backend/`, as the pre-commit hook does, so Django's test runner discovers every app's tests.

```powershell
Push-Location frontend
npm.cmd test
npm.cmd run lint
npm.cmd run lint:js
npm.cmd run build
Pop-Location

./backend/.venv/Scripts/python.exe backend/manage.py check
./backend/.venv/Scripts/python.exe -m black --check backend
./backend/.venv/Scripts/python.exe backend/manage.py makemigrations --check --dry-run

Push-Location backend
./.venv/Scripts/python.exe manage.py test --noinput
Pop-Location
```

To fix formatting in Bash:

```bash
backend/.venv/bin/python -m black backend
(cd frontend && npm run format)
```

To fix formatting in PowerShell:

```powershell
./backend/.venv/Scripts/python.exe -m black backend
Push-Location frontend
npm.cmd run format
Pop-Location
```

## Browser end-to-end checks

The Playwright browser suite is optional and is not part of CI. Run it from macOS, Linux or WSL: the runner starts Django with `backend/.venv/bin/python`, so it doesn't work from native Windows PowerShell yet. Install its Chromium build once per machine:

```bash
cd frontend
npx playwright install chromium
```

FFmpeg must be available, because the E2E preparation imports the bundled challenge packages. From `frontend/`, run:

```bash
npm run test:e2e
```

The command starts Django with `config.e2e` and the Vite development server, resets and seeds an isolated database and media folder under `backend/.e2e/`, and then runs every browser journey. It does not touch `backend/db.sqlite3`, `backend/media/`, or the tracked challenge source packages. Stop any existing development servers on ports 5173 or 8000 first, because the E2E runner starts its own and refuses to reuse them. To inspect or debug:

```bash
npm run e2e:prepare        # reset and seed without opening a browser
npm run test:e2e:ui        # Playwright UI mode
npm run test:e2e:headed    # watch the browser
npm run typecheck:e2e      # type-check the Playwright specs
npm run test:e2e:report    # open the last HTML report
```

The suite intentionally excludes the Django admin package import and the CLI-only `validate_challenges` command; `frontend/e2e/use-case-map.json` records those exclusions.

## Updating an existing clone

After pulling model changes, run `backend/.venv/bin/python backend/manage.py migrate` in Bash or `./backend/.venv/Scripts/python.exe backend/manage.py migrate` in PowerShell before restarting Django. For example, the timing-star migration backfills a saved outcome for existing runs. It doesn't read any audio or change any scores.

## Admin and database

For the management commands below, use `./backend/.venv/Scripts/python.exe` in PowerShell wherever a Bash example uses `backend/.venv/bin/python`.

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
# Playable challenges (requires ffprobe)
backend/.venv/bin/python backend/manage.py seed_kale_demo
backend/.venv/bin/python backend/manage.py import_challenges
backend/.venv/bin/python backend/manage.py seed_challenge_titles
backend/.venv/bin/python backend/manage.py load_vectors
```

**Windows PowerShell**

```powershell
$databaseFiles = @(
    'backend/db.sqlite3', 'backend/db.sqlite3-journal',
    'backend/db.sqlite3-wal', 'backend/db.sqlite3-shm'
)
foreach ($file in $databaseFiles) {
    if (Test-Path -LiteralPath $file) { Remove-Item -LiteralPath $file -ErrorAction Stop }
}

./backend/.venv/Scripts/python.exe backend/manage.py migrate
./backend/.venv/Scripts/python.exe backend/manage.py seed_local_superuser
# Playable challenges (requires ffprobe)
./backend/.venv/Scripts/python.exe backend/manage.py seed_kale_demo
./backend/.venv/Scripts/python.exe backend/manage.py import_challenges
./backend/.venv/Scripts/python.exe backend/manage.py seed_challenge_titles
./backend/.venv/Scripts/python.exe backend/manage.py load_vectors
```

- **Admin password:** Choose a new one when `seed_local_superuser` prompts you.
- **What survives:** Challenge media and source packages stay on disk. Reimport any extra playable challenges you need.
- **Vectors:** Reloading reuses the downloaded vector file if it's still there, and downloads a fresh copy if not.
- **Afterwards:** Recreate any groups or extra accounts, restart Django (see [Run the app](#run-the-app)), and sign in again.

## Editor

Open VS Code from your development terminal with `code .`. Select `backend/.venv/bin/python` in WSL, Linux, or macOS, or `backend/.venv/Scripts/python.exe` on native Windows. Install the recommended extensions. Format-on-save is already configured.

Activation is optional because the commands call the virtual environment’s Python directly.

## Troubleshooting

- **Changes don't appear in the browser:** Restart Vite and refresh. If backend changes don't show up, restart Django. Vite polls for file changes, so edits in mounted Windows folders are picked up.
- **Python can't create the environment:** Install the venv package for your Python version. Or, with uv, run `uv venv --python python3 --seed backend/.venv` and then install the requirements.
- **Switching between native Windows and WSL:** Create the virtual environment and install npm dependencies in the checkout for your target platform.
- **Missing frontend tools:** In `frontend/`, run `npm ci --include=dev --bin-links=true` in Bash or `npm.cmd ci --include=dev --bin-links=true` in PowerShell.
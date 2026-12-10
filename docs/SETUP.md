# Setup

## Before you start

Install Git, Node.js 24 with npm, and Python 3.14 or newer.

**On Windows, you must use WSL.** Install these tools inside WSL and use WSL Bash for setup, development, and commits. Use one Python environment at `backend/.venv`.

Run the commands below from the repository root unless noted otherwise.

### Install FFmpeg (audio normalization and challenge imports)

FFmpeg is required to run the challenge audio normalizer and to import challenges. Django uses `ffprobe` to validate every MP3 before publishing a package; imports fail if FFmpeg is unavailable or an audio file is not playable MP3 audio. FFmpeg is also required when starting a run or grading its first tone answer to measure the opening dialogue duration for the timing star. Viewing saved runs and completing later stages do not access audio files. It is a system package, so install it separately from the Python packages in `backend/requirements.txt`.

On macOS with Homebrew:

```bash
brew install ffmpeg
```

On Debian or Ubuntu, including WSL:

```bash
sudo apt update
sudo apt install ffmpeg
```

Confirm both tools are available:

```bash
ffmpeg -version
ffprobe -version
```

## First-time setup

Clone the repository and enter its folder:

```bash
git clone <repository-url>
cd bam-boo
```

Install frontend dependencies:

```bash
cd frontend
npm ci
cd ..
```

Create the backend environment, install dependencies, and prepare the database:

```bash
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.txt
backend/.venv/bin/python backend/manage.py migrate
backend/.venv/bin/python backend/manage.py seed_local_superuser
backend/.venv/bin/python backend/manage.py seed_kale_demo
```

Load the ConceptNet Numberbatch word vectors (a large download, so this takes a few minutes):

```bash
backend/.venv/bin/python backend/manage.py load_vectors
```

When a download is needed, the command creates the repository-root `data/` directory and caches `numberbatch-en-19.08.txt.gz` there. Git ignores this download. Tone grading reads the imported vectors from `backend/db.sqlite3`, so you can delete the cache after import. If the database already contains vectors, the command skips both downloading and loading by default. Use `--clear` to replace existing vectors or `--file` to select a local compressed vector file:

```bash
backend/.venv/bin/python backend/manage.py load_vectors --clear
backend/.venv/bin/python backend/manage.py load_vectors --file /path/to/numberbatch-en-19.08.txt.gz
```

Combine `--file` with `--clear` to load a different file when vectors are already present.

`seed_local_superuser` creates a development account in each clone's local database:

- **Username:** `admin`
- **Password:** choose it when prompted, then enter it again to confirm (input is hidden). The password must pass Django's configured password validators; there is no default password.
- **Email:** `admin@example.test`

Run the command interactively in a terminal. Blank, mismatched, or invalid passwords stop creation; rerun the command to try again. Use username `admin` and your chosen password on the frontend login page or at <http://127.0.0.1:8000/admin/>. The account and its profile are created together. Rerunning the command preserves an existing active superuser's password, email, and progress without prompting. If `admin` is already used by a regular or inactive account, the command stops without changing it; rename that account before rerunning. This account is for local development only, and the command requires `DEBUG=True`. For a deployed environment, use Django's `createsuperuser` command to create an administrator.

To change an existing local admin password, run:

```bash
backend/.venv/bin/python backend/manage.py changepassword admin
```

`seed_kale_demo` imports the bundled demo challenge so the frontend has a challenge to load. Run it again with `--force` after editing the demo package.

`seed_challenge_titles` creates metadata-only challenge rows from `backend/challenges/source_data/challenge_titles.json`. Each new row uses the `challenge_date` fixed in its JSON entry; rerunning skips existing slugs without updating them. The command does not accept `--start-date`. These rows have no conversation tree and appear on the calendar as coming soon, without being playable. When a package is ready, keep the seeded `name` and `challenge_date` in its manifest and import it with `--replace`; a plain import skips the existing slug. Run `validate_challenges` after imports. Use `--dry-run` to preview:

```bash
backend/.venv/bin/python backend/manage.py seed_challenge_titles --dry-run
backend/.venv/bin/python backend/manage.py seed_challenge_titles
backend/.venv/bin/python backend/manage.py import_challenges <slug> --replace
```

Tailwind is included in the frontend dependencies. The virtual environment, SQLite database, and build output stay local and are not committed.

### Enable pre-commit checks

Run this once per clone:

```bash
git config --local core.hooksPath .githooks
```

The hook runs the frontend and backend CI checks before each commit. A failed check blocks the commit. Checks include unstaged changes; the hook does not stage files or fix formatting.

## Updating an existing clone

After pulling model changes, apply migrations before restarting Django. The timing-star migration adds a saved outcome to each run and backfills existing results without reading audio or changing saved scores:

```bash
backend/.venv/bin/python backend/manage.py migrate
```

The challenge-attempt table stores every completion, including its original completion time and server receipt time, while user profiles store best whole-star scores from 0 to 3 and total star points. View full history under **Users → Challenge attempts** in Django admin; the frontend profile shows best scores only.

The optional signup group is selected from Django's existing groups. Create groups under **Authentication and Authorization → Groups** in Django admin; signup will list them automatically. Users without a group remain supported. You can inspect or edit the profile group in Django admin. The selection is not displayed elsewhere in the frontend.

## Run the app

Start Django in one terminal:

```bash
backend/.venv/bin/python backend/manage.py runserver
```

Start Vite in another:

```bash
cd frontend
npm run dev
```

Open the app at <http://localhost:5173>. Django runs at <http://127.0.0.1:8000>; check <http://127.0.0.1:8000/api/health/> if the backend seems unavailable.

## Check your changes

Run the same checks as CI:

```bash
bash .githooks/pre-commit
```

This runs both test suites, Django configuration and migration checks, Black and Prettier formatting checks, frontend lint, and the production build.

To fix formatting:

```bash
backend/.venv/bin/python -m black backend
cd frontend
npm run format
```

## Browser end-to-end checks

The Playwright browser suite is optional and is not part of CI. Install its Chromium build once per machine:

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

## Editor and database tools

For VS Code on Windows, open the project from WSL with `code .`. Select `backend/.venv/bin/python` as the Python interpreter and install the workspace's recommended extensions. Format-on-save is already configured.

The local database is `backend/db.sqlite3`.

To browse it through Django admin, sign in at <http://127.0.0.1:8000/admin/> with the default development account created during setup. To create a separate personal superuser, run:

```bash
backend/.venv/bin/python backend/manage.py createsuperuser
```

Keep Django running while using the admin site.

For SQL access, run:

```bash
backend/.venv/bin/python backend/manage.py dbshell
```

### Reset the local database to a clean slate

Stop Django with `Ctrl+C` and close database tools or other processes using SQLite. The following commands permanently delete all local database data, including users, passwords, groups, progress, challenge records, and loaded word vectors. Copy `backend/db.sqlite3` somewhere safe first if you want a backup.

From the repository root, delete the database and any SQLite journal files:

```bash
rm -f backend/db.sqlite3 backend/db.sqlite3-journal backend/db.sqlite3-wal backend/db.sqlite3-shm
```

Keep the migration files in the repository; deleting them is not part of a database reset.

To rebuild, first run `migrate`. It creates `backend/db.sqlite3` and applies all existing migrations, including the initial migrations that create the tables. Then recreate the admin account, import the demo challenge, and reload the word vectors:

```bash
backend/.venv/bin/python backend/manage.py migrate
backend/.venv/bin/python backend/manage.py seed_local_superuser
backend/.venv/bin/python backend/manage.py seed_kale_demo
backend/.venv/bin/python backend/manage.py load_vectors
```

Choose a new admin password when prompted. Demo imports require FFmpeg as described above. Reloading vectors reuses the cached download if present and downloads a fresh copy if needed. Database deletion leaves challenge media and source packages on disk; reimport any additional challenges you need and recreate any groups or other accounts. Restart Django using the command in [Run the app](#run-the-app), then sign in again with the recreated account.

## Troubleshooting

- **Changes are not appearing in the browser:** restart Vite (`cd frontend && npm run dev`) and refresh the page. File watching uses polling so changes in mounted Windows workspaces are detected. Restart Django after backend changes if its running process still serves old code.

- **Python cannot create the environment:** install the venv package for your Python version. If uv is installed, use `uv venv --python python3 --seed backend/.venv`, then install `backend/requirements.txt` as above.
- **Switching from Windows Python:** recreate `backend/.venv` inside WSL. A Windows environment cannot be reused there.
- **Missing frontend tools:** run `cd frontend && npm ci --include=dev --bin-links=true` from WSL. This also replaces packages previously installed by Windows npm.

You can activate Python with `source backend/.venv/bin/activate`, but activation is optional when using the explicit interpreter paths above. The hook uses that interpreter by default; set `BACKEND_PYTHON` to an absolute path only if you need an override.

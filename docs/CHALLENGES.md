# Challenges

A challenge is a **package**: a JSON manifest plus one MP3 and one transcript for each conversation turn.

- **SQLite stores:** IDs, names, dates, grading metadata and the conversation tree.
- **Local files store:** the audio and transcripts.

## Rules

- **Slug:** Every challenge has a unique, permanent `slug`. It names both the folder (`<slug>/`) and the manifest (`<slug>.json`). Don't change it after publishing, even if you rename or reschedule the challenge. The APIs identify challenges by slug only and never return the numeric database ID, which can differ between machines.
- **Name and date:** These must also be unique. Each `challenge_date` can hold only one challenge. An import fails if its date is already taken, and a batch of imports that share a date fails before anything is saved.
- **Taken dates:** `charged-twice` is on 2026-12-02 and `forgot-password-x3` is on 2026-12-03. The title backlog uses the weekdays from 2026-10-21 to 2026-12-01.

## Package layout

```text
backend/challenges/source_data/challenges/
├── charged-twice/
└── forgot-password-x3/
    ├── forgot-password-x3.json
    ├── audio/          a1.mp3 … a6.mp3, c1.mp3 … c7.mp3
    └── transcripts/    a1.txt … a6.txt, c1.txt … c7.txt
```

- **Where packages live:** Source packages are committed to Git. Importing publishes a copy to `backend/media/challenges/<slug>/`, which Django serves at `/media/challenges/<slug>/…`.
- **Not in Git:** `backend/media/` and SQLite are generated locally and aren't committed.
- **Backups:** Back up the source packages, including their MP3s, before editing them.

## Add a challenge

1. **Create the folders** with an unused name and slug:

   ```bash
   slug=account-locked
   mkdir -p "backend/challenges/source_data/challenges/$slug/"{audio,transcripts}
   ```

2. **Add one MP3 and one UTF-8 `.txt` file per turn.** Name each pair after the turn's `node_key` (for example `c1.mp3` and `c1.txt`). Customer turns are `"question"` and agent turns are `"response"`.

   Then normalize the audio from the repository root. This step needs FFmpeg installed.

   ```bash
   python3 scripts/normalize_audio.py   # --root <dir> to scan elsewhere
   ```

   The script normalizes MP3s in place to about −23 LUFS, with peaks no higher than −1.5 dBTP. It skips files that are already within the target, and checks each file before replacing the original.

3. **Write `<slug>.json`.** To offer branching choices, add more agent nodes to a customer's `children` array.

   ```json
   {
     "name": "Account Locked",
     "slug": "account-locked",
     "challenge_date": "2026-12-07",
     "difficulty": 1,
     "category": "account",
     "tone": "frustrated",
     "required_action": "unlock account",
     "conversation_tree": {
       "type": "question", "node_key": "c1",
       "text_file": "transcripts/c1.txt", "audio_file": "audio/c1.mp3",
       "children": [
         {
           "type": "response", "node_key": "a1",
           "text_file": "transcripts/a1.txt", "audio_file": "audio/a1.mp3",
           "children": [
             {
               "type": "question", "node_key": "c2",
               "text_file": "transcripts/c2.txt", "audio_file": "audio/c2.mp3",
               "children": []
             }
           ]
         }
       ]
     }
   }
   ```

4. **Import it.** Pass a slug to import one package, or leave it off to import every folder. On Windows, run these in WSL (see [SETUP.md](SETUP.md)).

   ```bash
   backend/.venv/bin/python backend/manage.py migrate
   backend/.venv/bin/python backend/manage.py import_challenges account-locked
   ```

The importer checks every package before installing anything. It confirms that:
- the slug matches the folder name
- the metadata is valid
- turn types alternate between customer and agent
- turn keys are unique and every path is the expected one
- all files are nonempty, and transcripts are UTF-8
- every MP3 passes `ffprobe` as playable MP3 audio with a valid duration

Metadata is converted to Django types, so `"difficulty": "1"` becomes `1`. Manifest paths are relative to the challenge folder, and the database stores them with a `challenges/<slug>/` prefix.

## Seed the title backlog

`source_data/challenge_titles.json` lists the titles and grading metadata for challenges whose packages haven't been written yet. Seeding it creates one placeholder row per new slug, on that entry's fixed date:

```bash
backend/.venv/bin/python backend/manage.py seed_challenge_titles --dry-run   # preview
backend/.venv/bin/python backend/manage.py seed_challenge_titles
```

- **Reruns:** Rerunning skips slugs that already exist and doesn't update them.
- **Dates:** Dates must be `YYYY-MM-DD`, and there's no `--start-date` option. To change the schedule, edit the JSON first.
- **Conflicts:** If a new entry's name or date already belongs to another slug, the command stops without creating anything.
- **Where placeholders appear:** Placeholders have no conversation tree. They fill the calendar and All Challenges for demos and testing, show as coming soon, and can't be played.

**To publish a placeholder,** write its package using the seeded `name` and `challenge_date`, then replace the placeholder row:

```bash
backend/.venv/bin/python backend/manage.py import_challenges <slug> --replace
```

Without `--replace`, the importer skips the slug. If you use a different date, it will either clash with another reserved day or lose the placeholder's slot. `validate_challenges` lists any rows that still have no tree.

## Update a challenge

Edit the source package, then replace the published copy:

```bash
backend/.venv/bin/python backend/manage.py import_challenges forgot-password-x3 --replace
```

- **What's kept:** Replacing keeps the database ID and slug. It stages a complete media folder first, and restores the previous files if saving fails.
- **New challenges:** For a different challenge, make a new slug instead of reusing one.
- **Demo shortcut:** `seed_kale_demo` imports `forgot-password-x3`. Its `--force` flag works the same as `--replace`.
  - **Floating date:** The demo's date floats. The API always reports `forgot-password-x3` on the current calendar day (America/Toronto), so the calendar, home card and streak can be demonstrated on any day. Its `challenge_date` in the manifest only reserves a unique slot in the database. It counts as done only on the day it was completed, so it can be played again each day. See `challenges/domain/demoChallenge.py`.
  - **IDs:** Django assigns the numeric ID on first import, so IDs can differ across databases. Replacement preserves the existing ID within a database. Use the slug to identify the same challenge across machines.

## Publish through Django admin

Staff can import challenges without shell, Git or server access. Use a staff account in a `Challenge publishers` group, with only the challenge view, add and change permissions. Don't use a superuser for routine publishing.

1. Zip one complete package folder, so the folder is the archive's only top-level entry.
2. Go to `/admin/` → **Challenges** → **Import challenge package**, and choose the ZIP. Only tick **Replace an existing challenge with this slug** when updating a challenge.
3. Nothing changes until the package passes validation. A successful import reports the name, slug, date and turn count. A failed import reports the exact problem and leaves everything untouched.

**Validation:** Admin imports use the same rules as `import_challenges`. They also reject:
- path traversal, absolute paths, backslashes and symlinks
- encrypted, duplicate, unsupported or corrupt entries
- archives over the size limits

`__MACOSX`, `.DS_Store` and `._*` files are ignored. The limits are `CHALLENGE_IMPORT_MAX_ARCHIVE_BYTES`, `CHALLENGE_IMPORT_MAX_UNCOMPRESSED_BYTES` and `CHALLENGE_IMPORT_MAX_FILES` in `backend/config/settings.py`.

**Where imports go:** Admin imports write to both `media/challenges/<slug>/` and `source_data/challenges/<slug>/`. The source copy is the canonical one used for validation and recovery, so keep `source_data/challenges/` writable and persistent in production.

**Editing:** The admin add form is disabled, and imported fields are read-only. To change a challenge, upload an updated package with **Replace**. That keeps the database, media and source in sync.

**Backups:** Back up `backend/db.sqlite3`, `backend/media/challenges/` and `backend/challenges/source_data/challenges/` together before importing.

## Validate before deploying

Run this after imports and before deploying, while no import is running:

```bash
backend/.venv/bin/python backend/manage.py validate_challenges
```

It's read-only. It prints `OK` and exits with `0` only when everything is ready for production. Otherwise it prints one `ERROR: ...` line per problem and exits with a non-zero code. It checks:

- **Database:** Integrity and applied migrations.
- **Rows:** Every challenge passes model validation and has a nonempty tree.
- **Paths:** Every tree node has exactly the expected transcript and audio paths.
- **Published files:** Each one exists under `MEDIA_ROOT`, is a regular nonempty readable file, and matches the URL the API returns.
- **Transcripts:** Valid UTF-8 and not blank.
- **Configuration:** `MEDIA_ROOT` and `source_data/challenges/` exist, and `MEDIA_URL` is set.
- **Source packages:** Every challenge has one, its metadata and tree match the database, and every file is byte-identical to its published copy.

Challenges imported before source copies were kept must be re-imported, or have their media folders copied into `source_data/challenges/`, before validation can pass.

It doesn't check duplicate dates, schedule coverage, orphaned or unreferenced files, tree size, admin logs or non-challenge models.
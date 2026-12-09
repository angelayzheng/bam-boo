# API Endpoints

Errors return `{"detail": "<message>"}` unless noted otherwise.

## Challenges

A **challenge summary** looks like this:

```json
{
  "name": "<challenge name>",
  "slug": "<challenge slug>",
  "challenge_date": "<YYYY-MM-DD>",
  "difficulty": 1,
  "category": "<category>"
}
```

### `GET /api/challenges/<slug>/`

Returns one challenge summary. An unknown slug returns 404 `Challenge not found.`

### `GET /api/challenges/?category=&date=&difficulty=&name=`

Returns `{"challenges": [<summary>, ...]}`, or an empty array if nothing matches. All filters are optional. An invalid filter returns 400 (for example, `Invalid category filter.`).

- **`category`, `difficulty` (1–5), `date`:** Must match exactly. `date` has to be written `YYYY-MM-DD`; compact and ISO-week dates return 400.
- **`name`:** Searched on the backend, ignoring case. It matches substrings, keywords in any order, and typos: `pass`, `password forgot`, and `passwrd` all match `Forgot Password x3`.
  - Every keyword must match. In searches with more than one keyword, 1–2 character words are ignored, but a short search on its own still works.
  - Typo matching only works for searches of 5 or more characters.
  - Results are ranked in this order: exact name, then phrase substring, then keyword match, then fuzzy full-name match.

### `POST /api/challenges/<slug>/attempts/`

Send `{}` to start a run. Returns 201 with the opening [run snapshot](#run-snapshot): `stage: "tone"`, empty `conversation` and `choices`, and `null` tone fields. The challenge must have a conversation tree. An unknown slug returns 404.

## Attempts

A run moves through these stages: `tone` → `conversation` → `action` → `completed`.

Request bodies are validated before the run is looked up, so a malformed body returns 400 even when the run is missing, belongs to another account or is at the wrong stage.

### Run snapshot

Every attempt endpoint returns this:

```json
{
  "attempt_id": "<UUID>",
  "stage": "<tone | conversation | action | completed>",
  "challenge": { "...": "challenge summary" },
  "opening": {
    "id": "<node key>",
    "type": "question",
    "transcript_url": "media/<relative transcript path>",
    "audio_url": "media/<relative audio path>"
  },
  "conversation": [
    { "id": "<node key>", "type": "<question | response>", "transcript_url": "...", "audio_url": "..." }
  ],
  "choices": [
    { "id": "<node key>", "type": "response", "transcript_url": "...", "audio_url": "...", "choice_id": "<zero-based index as a string>" }
  ],
  "tone_correct": null,
  "tone_time": null,
  "tone_speed_correct": null,
  "tone_similarity": 0.85,
  "action_correct": true,
  "score": 2,
  "required_action": "<string>",
  "completed_at": "<ISO-8601 timestamp>"
}
```

- **`choices`:** The response nodes the agent can pick right now. Transcript and audio are fetched from their media URLs.
- **Tone fields:** Before the first tone answer is graded, `tone_correct`, `tone_time` and `tone_speed_correct` are `null`, and `tone_similarity` is left out.
  - After that, they're filled in. `tone_time` is the time taken on the first graded answer and doesn't change on retries.
  - `tone_correct` and `tone_similarity` always reflect the latest graded answer.
- **Completion fields:** `action_correct`, `score`, `required_action` and `completed_at` only appear once `stage` is `completed`.

### `GET /api/attempts/<uuid>/`

Returns the current snapshot. An unknown ID returns 404 `Attempt not found.` A run that belongs to another signed-in account returns 403.

### `POST /api/attempts/<uuid>/tone/`

Body: `{"answer": "<tone guess>"}`, up to 200 characters.

- **Correct:** Returns `stage: "conversation"` with the current choices.
- **Incorrect:** Returns 200 with `stage: "tone"`, `tone_correct: false`, and empty `conversation` and `choices`, so the client can retry.
- **Errors:**
  - 400: invalid JSON, wrong answer shape, or answer too long
  - 422: the answer word isn't recognized
  - 404: the attempt doesn't exist
  - 503: tone vectors aren't available

### `POST /api/attempts/<uuid>/choices/`

Body: `{"choice_id": "<id from the current snapshot>"}`, one to four digits. Returns the snapshot with the chosen response and any follow-up question added to `conversation`, plus the next choices. An invalid choice or body returns 400. Calling this at the wrong stage returns 409.

### `POST /api/attempts/<uuid>/continue/`

Send `{}` once there are no choices left. Moves the run to `stage: "action"`. An invalid body, or choices still remaining, returns 400. Calling this at the wrong stage returns 409.

### `POST /api/attempts/<uuid>/action/`

Body: `{"answer": "<action answer>"}`, up to 200 characters. Returns the completed snapshot. If the run belongs to a user, it's also recorded on their profile. An invalid body returns 400. Calling this at the wrong stage returns 409.

## Calendar

### `GET /api/calendar/?year=&month=`

Returns one month for the calendar: `{"year": 2026, "month": 12, "days": [...]}`, with one entry per day in date order. It works for guests and signed-in users; the session identifies the user, so no username is sent.

```json
{
  "date": "2026-12-03",
  "status": "available",
  "stars": null,
  "playable": true,
  "slug": "forgot-password-x3",
  "name": "Forgot Password x3",
  "difficulty": 1,
  "category": "account"
}
```

- **`status`:** `completed`, `available` (today, not completed yet), `upcoming`, `missed` or `none` (no challenge that day). Guests never see `completed`.
- **`stars`:** 0-3, only set when `status` is `completed`.
- **`playable`:** `false` for placeholder challenges that have no conversation tree yet. They still appear on the calendar but can't be started until their package is imported.
- **Empty days:** The challenge fields are `null`.
- **Errors:** A missing or non-numeric `year` or `month`, a year outside 1-9999, or a month outside 1-12 returns `400` (for example `year and month are required integers.` or `Month must be between 1 and 12.`). Methods other than GET return `405`.

## Health

### `GET /` and `GET /api/health/`

Return a small status JSON. Fly checks `/api/health/` during each deploy.

## Users and profiles

### `GET /api/avatars/`

Returns the avatar catalog. It's public, supports only `GET` and `HEAD` (other methods return 405), and is cached for 60 seconds.

```json
{
  "version": "1",
  "default": "summer",
  "avatars": [
    { "id": "summer", "label": "Fox", "asset_url": "/static/users/avatars/summer.svg?v=1" }
  ],
  "fallback": { "label": "Default", "asset_url": "/static/users/avatars/fallback.svg?v=1" }
}
```

- **Single source of truth:** This catalog defines the avatar IDs, labels, default and image URLs. The frontend must not keep its own list.
- **IDs only elsewhere:** Account, profile and leaderboard responses include only the avatar ID, and the frontend looks it up here.
- **Adding avatars:** IDs never change, so adding one just appends it to the catalog, with no migration needed. Asset URLs include the catalog version so browsers fetch new images instead of cached ones.
- **Production:** `/static/` must be served through Django's collected static files or a CDN.

### `GET /api/users/<username>/`

Returns a user's public profile:

```json
{
  "slug": "<username>",
  "challenge_scores": { "<challenge slug>": 2 },
  "total_score": 2.0,
  "name": "<full name or username>",
  "team": "<team slug or empty string>",
  "challenge_days": ["<YYYY-MM-DD>"],
  "avatar": "summer"
}
```

- **`challenge_days`:** Each day (Toronto time) the user completed at least one challenge, including replays and catch-ups. Sorted oldest first, with no duplicates. The home page streak is calculated from this.
- **No email:** Public profiles never include email. The account owner gets it from `GET /api/users/auth/me/`.
- **Missing user:** Returns Django's HTML 404 page.

### `POST /api/users/<username>/`

Updates the signed-in user's own account. The body can include any of `name`, `team`, `avatar` and `email`, all as strings.

- **What gets changed:** Fields you leave out stay as they are. An empty `email` or `team` clears that field. `avatar` must be an ID from the catalog. If you send `slug`, it must match the URL.
- **Read-only fields:** Sending `challenge_scores`, `total_score` or `challenge_days` returns 400, even if the value hasn't changed.
- **Response:** The public profile, without email.
- **Errors:**
  - 400: malformed body, unknown fields, or wrong types (checked before anything else)
  - 401: not signed in
  - 403: trying to edit someone else's profile
  - HTML 404: the user doesn't exist
  - CSRF protection applies.

### `GET /api/users/leaderboard/`

Returns a public, read-only ranking of at most ten profiles. Profiles are
ordered by `total_score` from highest to lowest, then by `user_id` from
lowest to highest for deterministic ties. The response status is 200, with
an empty `leaderboard` array when no profiles exist:

```json
{ "leaderboard": [{ "user_id": 12, "username": "<username>", "avatar": "summer", "total_score": 2 }] }
```

### `GET /api/users/<user_id>/profile/`

Returns a user's public scores and progress. A missing user returns 404.

```json
{
  "user_id": 12,
  "username": "<username>",
  "avatar": "summer",
  "total_score": 2,
  "completed_challenges": 1,
  "scores": { "<challenge slug>": 2 }
}
```

### `POST /api/users/me/scores/<challenge_slug>/`

Claims a completed run, such as one finished as a guest, for the signed-in user. Body: `{"attempt_id": "<UUID>"}`. Returns the progress object above with an `attempt` added:

```json
"attempt": { "attempt_id": "<UUID>", "challenge_slug": "<challenge slug>", "score": 2, "completed_at": "<ISO-8601 timestamp>" }
```

- **Success:** 201 for a new claim, 200 if it was already claimed.
- **Errors:**
  - 401: not signed in
  - 400, 404 or 409: the run is missing, doesn't match, isn't finished, or conflicts with another claim

## Authentication

Signup, login and `/me/` all return the same **user response**:

```json
{
  "user": { "id": 12, "username": "<username>", "email": "<email or empty string>", "avatar": "summer" },
  "csrfToken": "<token>"
}
```

| Endpoint | Details |
| --- | --- |
| `GET /api/users/auth/csrf/` | Sets the CSRF cookie and returns `{"csrfToken": "<token>"}`. |
| `POST /api/users/auth/signup/` | Requires `username` and `password`. Optional: `email`, and `group_id` (a positive integer or `null`). Returns 201 and signs the new user in. Invalid data returns 400 with an `errors` object keyed by field. A malformed request returns 400 with `detail`. |
| `POST /api/users/auth/login/` | Body: `username` and `password`. Bad credentials return 401 `Invalid username or password.` |
| `POST /api/users/auth/logout/` | Ends the session and returns `{"detail": "Logged out."}`. |
| `GET /api/users/auth/me/` | Returns the user response. Not signed in returns 401 `Authentication required.` |
| `GET /api/users/groups/` | Returns the groups available at signup: `{"groups": [{"id": 3, "name": "<group name>"}]}`. The list can be empty. |

## Media files (development)

When `DEBUG` is on, `/media/<path>` serves files from the media directory. These responses are the raw transcript or audio files, not JSON.

## Not implemented

- **`POST /api/users/<username>/add_challenge`:** Doesn't exist. Scores are saved when a run is completed, or when a guest run is claimed through `POST /api/users/me/scores/<challenge_slug>/`.
- **Tone similarity endpoint:** There isn't a separate one. Tone grading happens in `POST /api/attempts/<uuid>/tone/`.
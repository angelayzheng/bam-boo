# API Endpoints

## Challenges

### `GET /api/challenges/<slug>/`

Returns public metadata for one challenge. Unknown slugs return
`{"detail":"Challenge not found."}` with status 404.

```json
{
  "name": "<challenge name>",
  "slug": "<challenge slug>",
  "challenge_date": "<YYYY-MM-DD>",
  "difficulty": 1,
  "category": "<category>"
}
```

### `GET /api/challenges/?category=<category>&date=<YYYY-MM-DD>&difficulty=<1-5>&name=<text>`

All filters are optional. Category, date, and difficulty match strictly. Name
search is case-insensitive and accepts substrings, keywords in any order, and
typos: `pass`, `password forgot`, and `passwrd` all match `Forgot Password x3`.
One- and two-character terms are ignored in multi-keyword queries; short whole
queries still work. Typo matching requires at least five characters. All remaining
keywords must match. Exact names rank first, followed by phrase substrings,
keyword matches, and fuzzy full-name matches. Matching runs on the backend.
The response is an object containing matching challenge
summaries (an empty array when none match):

```json
{
  "challenges": [
    {
      "name": "<challenge name>",
      "slug": "<challenge slug>",
      "challenge_date": "<YYYY-MM-DD>",
      "difficulty": 1,
      "category": "<category>"
    }
  ]
}
```

Invalid filter values return status 400 and a `detail` string, for example
`{"detail":"Invalid category filter."}`.
Dates must use exactly `YYYY-MM-DD`; compact dates and ISO-week dates return 400.

### `POST /api/challenges/<slug>/attempts/`

Send an empty JSON object (`{}`). A successful response has status 201 and
returns the opening run snapshot. The challenge must have a conversation tree.

```json
{
  "attempt_id": "<UUID>",
  "stage": "tone",
  "challenge": {
    "name": "<challenge name>",
    "slug": "<challenge slug>",
    "challenge_date": "<YYYY-MM-DD>",
    "difficulty": 1,
    "category": "<category>"
  },
  "opening": {
    "id": "<node key>",
    "type": "question",
    "transcript_url": "media/<relative transcript path>",
    "audio_url": "media/<relative audio path>"
  },
  "conversation": [],
  "choices": [],
  "tone_correct": null,
  "tone_time": null,
  "tone_speed_correct": null
}
```

An unknown challenge returns status 404 with
`{"detail":"Challenge not found."}`. The `attempt_id` is used by the attempt
endpoints below. Transcript and audio contents are fetched from the returned
media URLs.

## Attempts

Every attempt endpoint uses the run snapshot shown here. Node `type` is
`question` or `response`. `choices` contain response nodes that can currently
be selected. The `tone_similarity` field appears after tone grading; completion
fields appear only when `stage` is `completed`.

```json
{
  "attempt_id": "<UUID>",
  "stage": "<tone | conversation | action | completed>",
  "challenge": {
    "name": "<challenge name>",
    "slug": "<challenge slug>",
    "challenge_date": "<YYYY-MM-DD>",
    "difficulty": 1,
    "category": "<category>"
  },
  "opening": {
    "id": "<node key>",
    "type": "question",
    "transcript_url": "media/<relative transcript path>",
    "audio_url": "media/<relative audio path>"
  },
  "conversation": [
    {
      "id": "<node key>",
      "type": "<question | response>",
      "transcript_url": "media/<relative transcript path>",
      "audio_url": "media/<relative audio path>"
    }
  ],
  "choices": [
    {
      "id": "<node key>",
      "type": "response",
      "transcript_url": "media/<relative transcript path>",
      "audio_url": "media/<relative audio path>",
      "choice_id": "<zero-based index as a string>"
    }
  ],
  "tone_correct": null,
  "tone_time": null,
  "tone_speed_correct": null,
  "tone_similarity": 0.85,
  "action_correct": true,
  "score": 2,
  "required_action": "<string; present when completed>",
  "completed_at": "<ISO-8601 timestamp>"
}
```

Before tone grading, the three tone result fields are `null` and
`tone_similarity` is omitted. After the first graded attempt, `tone_correct` and
`tone_speed_correct` are booleans and `tone_time`/`tone_similarity` are numbers.
`tone_time` is the elapsed time of the first graded attempt and does not change
on retries; `tone_correct` and `tone_similarity` reflect the most recent graded
attempt. The four completion fields are omitted until the run is completed.

### `GET /api/attempts/<uuid>/`

Returns the current run snapshot. Unknown IDs return status 404 with
`{"detail":"Attempt not found."}`. A run owned by another signed-in account
returns status 403 with a `detail` string.

### `POST /api/attempts/<uuid>/tone/`

Request:

```json
{
  "answer": "<tone guess>"
}
```

Returns the snapshot after tone grading. A correct tone returns
`stage: "conversation"` with the current response choices. An incorrect tone is
a normal graded result: it returns status 200 with `stage: "tone"`,
`tone_correct: false`, and empty `conversation`/`choices` so the client can
retry. Answers are limited to 200 characters. Invalid JSON, answer shape, or
answer length returns status 400; an unknown answer word returns 422; a missing
attempt returns 404; unavailable tone vectors return 503. Errors use
`{"detail":"<message>"}`.

### `POST /api/attempts/<uuid>/choices/`

Request (use a `choice_id` from the current snapshot):

```json
{
  "choice_id": "<zero-based index as a string>"
}
```

Returns the updated snapshot, including the selected response and any follow-up
question in `conversation`, and the next available choices. Invalid choice or
body returns status 400; an invalid stage transition returns 409. Errors use a
`detail` string.

### `POST /api/attempts/<uuid>/continue/`

Send `{}` after there are no choices left. Returns the snapshot with
`stage: "action"`. Invalid body or remaining choices return status 400; an
invalid stage transition returns 409. Errors use a `detail` string.

### `POST /api/attempts/<uuid>/action/`

Request:

```json
{
  "answer": "<action answer>"
}
```

Returns the completed run snapshot, including `action_correct`, `score`,
`required_action`, and `completed_at`. Invalid body returns status 400; an
invalid stage transition returns 409. Errors use a `detail` string. Completing
a user-bound run also records it on that user's profile.

## Users and profiles

### `GET /api/avatars/`

Returns the backend-owned avatar catalog. The endpoint is public, supports `GET`
and `HEAD`, and is cacheable for 60 seconds.

```json
{
  "version": "1",
  "default": "summer",
  "avatars": [
    {
      "id": "summer",
      "label": "Fox",
      "asset_url": "/static/users/avatars/summer.svg?v=1"
    }
  ],
  "fallback": {
    "label": "Default",
    "asset_url": "/static/users/avatars/fallback.svg?v=1"
  }
}
```

The catalog is the source of truth for selectable avatar IDs, labels, defaults,
and sprite URLs. The frontend must not keep a separate static avatar list. Asset
URLs include the catalog version for cache busting. Avatar IDs are permanent;
adding an avatar appends to the catalog and does not require a database
migration. Account, profile, and leaderboard responses carry only the avatar ID;
the frontend resolves it through this catalog. Production must serve `/static/`
through Django's collected static files or a CDN. `GET` and `HEAD` are supported;
other methods return 405.

### `GET /api/users/<username>/`

Returns the requested user's profile:

```json
{
  "slug": "<username>",
  "challenge_scores": {
    "<challenge slug>": 2
  },
  "total_score": 2.0,
  "name": "<full name or username>",
  "team": "<team slug or empty string>",
  "login_days": ["<YYYY-MM-DD>"],
  "avatar": "summer"
  "challenge_days": ["<YYYY-MM-DD>"]
}
```
`challenge_days` lists the calendar days (America/Toronto) on which the user
completed at least one challenge, sorted oldest first with no duplicates. It
includes replays and catch-ups on the day they were completed. The home page
streak is computed from this field, not from `login_days`.

Selectable avatar values come from `GET /api/avatars/`. Public profile responses
never include email; the account owner reads it through
`GET /api/users/auth/me/`. A missing user returns Django's HTML 404 response.

### `POST /api/users/<username>/`

Updates the signed-in user's own account details. The request accepts any subset
of `name`, `team`, `avatar`, and `email`, all strings. Avatar IDs must come from
`GET /api/avatars/`. Empty email/team clears the field; omitted fields are
preserved. `slug`, if supplied, must match the URL.
`challenge_scores`, `total_score`, `login_days`, and `challenge_days` are read-only:
each is rejected with 400, including unchanged values. Scores are written through
completed-run recording, and login history cannot be supplied by a profile client.

The successful response is the public profile object above and omits email even
when email was updated. Malformed bodies, unknown fields, and invalid types
return 400 before use-case dispatch. For valid input, anonymous requests return
401, attempts to update another user's profile return 403, and unknown users
return HTML 404. CSRF protection still applies. Other errors use
`{"detail":"<message>"}`.

### `GET /api/users/leaderboard/`

Returns a public, read-only ranking of at most ten profiles. Profiles are
ordered by `total_score` from highest to lowest, then by `user_id` from
lowest to highest for deterministic ties. The response status is 200, with
an empty `leaderboard` array when no profiles exist:

```json
{
  "leaderboard": [
    {
      "user_id": 12,
      "username": "<username>",
      "avatar": "summer",
      "total_score": 2
    }
  ]
}
```

### `GET /api/users/<user_id>/profile/`

Returns public score and progress data:

```json
{
  "user_id": 12,
  "username": "<username>",
  "avatar": "summer",
  "total_score": 2,
  "completed_challenges": 1,
  "scores": {
    "<challenge slug>": 2
  }
}
```

A missing user ID returns status 404 with a `detail` string.

### `POST /api/users/me/scores/<challenge_slug>/`

Claim a completed run for the signed-in user. Request:

```json
{
  "attempt_id": "<UUID>"
}
```

Returns the public profile progress object above, with an additional `attempt`:

```json
{
  "user_id": 12,
  "username": "<username>",
  "avatar": "summer",
  "total_score": 2,
  "completed_challenges": 1,
  "scores": {
    "<challenge slug>": 2
  },
  "attempt": {
    "attempt_id": "<UUID>",
    "challenge_slug": "<challenge slug>",
    "score": 2,
    "completed_at": "<ISO-8601 timestamp>"
  }
}
```

New claims return status 201; repeated claims return 200. Anonymous requests
return 401; missing, mismatched, incomplete, or conflicting runs return an
appropriate 400, 404, or 409 response with a `detail` string.

## Authentication

### `GET /api/users/auth/csrf/`

Also sets the CSRF cookie.

```json
{
  "csrfToken": "<token>"
}
```

### `POST /api/users/auth/signup/`

Request requires `username` and `password`; `email` and `group_id` are optional.
`group_id` must be a positive integer or `null`. On success, status 201 signs
the new user in and returns:

```json
{
  "user": {
    "id": 12,
    "username": "<username>",
    "email": "<email or empty string>",
    "avatar": "summer"
  },
  "csrfToken": "<token>"
}
```

Invalid signup data returns status 400 with an `errors` object keyed by field,
or a `detail` string for malformed requests. Signup, login, and `/me/` all return
the same user shape, including the avatar ID resolved from the user's profile.

### `POST /api/users/auth/login/`

Request:

```json
{
  "username": "<username>",
  "password": "<password>"
}
```

On success returns the same user-and-token object as signup. Invalid credentials
return status 401 with `{"detail":"Invalid username or password."}`.

### `POST /api/users/auth/logout/`

Ends the current session and returns:

```json
{
  "detail": "Logged out."
}
```

### `GET /api/users/auth/me/`

Returns the same user-and-token object as signup for an authenticated session.
Otherwise returns status 401 with
`{"detail":"Authentication required."}`.

### `GET /api/users/groups/`

Returns groups available during signup (the array can be empty):

```json
{
  "groups": [
    {
      "id": 3,
      "name": "<group name>"
    }
  ]
}
```

## Media files (development)

When Django `DEBUG` is enabled, `/media/<path>` serves files from the media
directory. Challenge snapshots return the transcript and audio paths as URLs;
the transcript and audio responses are file contents rather than JSON objects.

## Not separate API endpoints

- `POST /api/users/<username>/add_challenge` is not implemented. Scores are
  recorded on run completion or by claiming a guest run through
  `POST /api/users/me/scores/<challenge_slug>/`.
- There is no standalone tone similarity endpoint; tone grading is part of
  `POST /api/attempts/<uuid>/tone/`.

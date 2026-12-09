# Backend Clean Architecture Migration Plan

## Goal

Keep business rules independent of Django, SQLite, HTTP and vector storage, while keeping the existing API contract unchanged. The frontend has its own plan: [CLEAN_ARCHITECTURE_MIGRATION_PLAN_FRONTEND.md](CLEAN_ARCHITECTURE_MIGRATION_PLAN_FRONTEND.md).

## Layers

1. **Entities** (`domain/`): framework-free rules, such as tree validation, answer matching, star scoring, run transitions and profile scoring.
2. **Use cases** (`useCases/<name>/`): each one coordinates a single application goal through entities and ports. They never import Django, ORM models, HTTP classes or adapters.
3. **Adapters** (`adapters/`): parse HTTP and command input, implement ports with Django, SQLite, files or vectors, and present the output.
4. **Configuration** (`config/container.py`): wires use cases to adapters.

Dependencies point inward. Views and commands only parse input, call a use case and return the result. ORM queries, file access, status codes and response formatting belong in adapters.

## Layout

Each use case gets its own folder. Shared port protocols live in the app's `useCases/ports.py`, but interactors never go there.

```text
play/
├── domain/        attempt.py, run.py, answerMatching.py, starRules.py
├── useCases/
│   ├── ports.py
│   ├── manageChallengeRun/      Interactor.py, InputBoundary.py, InputData.py, OutputBoundary.py, OutputData.py
│   └── recordChallengeAttempt/  (same roles)
├── adapters/
│   ├── manageChallengeRun/      Controller.py, Presenter.py
│   ├── recordChallengeAttempt/  Controller.py, Presenter.py
│   └── repositories.py, unitOfWork.py, vectorToneMatcher.py
└── models.py
```

**Naming** (full rules in [CONTRIBUTING.md](CONTRIBUTING.md#backend-naming)):
- **Folders:** camelCase.
- **Files inside a use-case folder:** PascalCase and named by role (`Interactor.py`), without repeating the use-case name.
- **Other modules:** camelCase.
- **Tests:** `test<Subject>.py`.
- **Management commands:** snake_case.

Skip empty boilerplate files.

## App ownership

| App | Owns |
| --- | --- |
| `challenges/` | `Challenge`, `ConversationNode`; browsing, search, metadata, package import and validation |
| `play/` | `Run`, `Attempt`, `AnswerMatching`, `StarRules`; run lifecycle and attempt recording |
| `users/` | `Profile`, avatar catalog; sessions, groups, profiles, leaderboard, guest-run claims |
| `tone/` | Tone vectors and `load_vectors`; `DjangoToneVectorRepository`, the `ToneVectorRepository` adapter the play tone matcher reads through |
| `config/` | Settings, root routes, dependency wiring |

Models and migrations stay at the app boundary. Repositories convert between ORM rows and domain entities. Play reaches challenges, profiles, runs, tone matching and transactions only through ports.

## Use-case status

| App | Migrated | Not yet migrated |
| --- | --- | --- |
| `challenges/` | `getChallenge`, `searchChallenges`, `browseChallenges`, `importChallengePackage`, `validateChallenges` | — |
| `play/` | `manageChallengeRun`, `recordChallengeAttempt` | — |
| `users/` | `signUp`, `logIn`, `logOut`, `getCurrentUser`, `listAvatars`, `viewProfile`, `updateProfile`, `listGroups`, `getLeaderboard` | `claimGuestAttempt` |

**Notes:**
- **`manageChallengeRun`:** Covers starting a run, reading snapshots (the old `GetChallengeForPlay` goal), grading tone through the `ToneMatcher` port (the old `GradeTone` goal), choosing responses, continuing, and grading the action. Keep these together only while they share one run boundary.
- **`getChallenge`:** Separate from the run workflow. It only returns public metadata.
- **`listGroups`:** `signup_groups` dispatches to the `ListGroups` interactor through `build_list_groups_use_case`, with the `GroupRepository` port and its controller and presenter in `users/adapters/listGroups/`.
- **`getLeaderboard`:** Reads the top 10 through its own repository port and breaks score ties by `user_id`. `LIMIT = 10` lives in the interactor; move it into input data if pagination is added.
- **Guest claims:** The claim endpoint lives in `users/adapters/views.py` and sends claims to `recordChallengeAttempt`. A dedicated `claimGuestAttempt` use case doesn't exist yet.
- **`viewProfile` and `updateProfile`:**
  - `viewProfile` (the old `getProfile` goal) serves both profile read routes.
  - `updateProfile` receives typed changes after the controller has parsed the JSON. It handles authorization, email validation, unique team slugs and the account and profile transaction.
  - Profile rules live in `users/domain/profileChanges.py` and the domain `Profile`.
  - Writes are limited to account details. Public responses leave out email.
- **Auth:** `signUp`, `logIn` and `logOut` depend on the `AuthenticationGateway` port. `DjangoAuthenticationGateway` handles `UserCreationForm`, credential checks and sessions. Request-scoped gateways and CSRF providers are passed in through container builders.
- **Not use cases:** Health and status routes, CSRF issuance, static and media serving, and `load_vectors`.

**Tests:**
- **Fake ports:** `play/testManageChallengeRun.py`, `challenges/testGetChallenge.py`, `users/testGetCurrentUser.py`, `users/testAuthUseCases.py`, `users/testProfileUseCases.py`, `users/testProfileDomain.py`
- **Leaderboard:** `users/testGetLeaderboard.py`, plus `LeaderboardApiTests` in `users/testProfileAPI.py`
- **Endpoints:** `users/testScores.py`, `challenges/tests.py`, `users/tests.py`, `users/testGroups.py`, `users/testProfileAPI.py`

## Migration steps

1. **Pin the contract.** Use the endpoint docs and tests to capture the request, response, status and persistence behavior before you change anything.
2. **Move one use case at a time.** Add its domain rules and ports, then its `useCases/<name>/` folder and interactor.
3. **Add adapters and wiring.** Implement the ports, add the controller and presenter, and register them in `config/container.py`. The view or command should only parse and dispatch.
4. **Keep transactions atomic.** Lock and recheck state when needed. One completion (the run state, attempt history and profile score) must commit or roll back as a whole.
5. **Remove duplicates.** Delete the old copy of each rule once the use case owns it. Update `docs/ARCHITECTURE.md` when routes, ownership or directories change.

Apps can be migrated independently. Only add database migrations when the stored schema changes.

## Done when

- The use case lives in its own `useCases/<name>/` folder.
- Its interactor depends only on entities and ports.
- Views and commands contain no business rules or direct ORM access for it.
- Its presenter keeps the documented response shape and status codes.
- It has fake-port unit tests and endpoint tests.
- Any route or structural changes are reflected in `docs/ARCHITECTURE.md`.
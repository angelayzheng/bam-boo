# Test Strategy and Phase 0 Baseline

**Status:** P0 and P1 complete; suite consolidated to ~7.8k LOC
**Date:** 2026-12-02
**Scope:** Backend Django tests and frontend Node tests
**Baseline commit:** `11acc96` (`fix: dynamic header streak (#46)`)
**Metrics captured:** after the Phase 0–2 commits on `refactor_tests`

## 1. Purpose

This document is the working reference for keeping the test suite aligned with the
Clean Architecture boundaries described in
[CLEAN_ARCHITECTURE_MIGRATION_PLAN_BACKEND.md](CLEAN_ARCHITECTURE_MIGRATION_PLAN_BACKEND.md)
and
[CLEAN_ARCHITECTURE_MIGRATION_PLAN_FRONTEND.md](CLEAN_ARCHITECTURE_MIGRATION_PLAN_FRONTEND.md).

The test suite is healthy: every test passes and line coverage is high. The main
risk is not missing happy paths. It is duplicate assertions across layers, weak
fault isolation, a small number of false-confidence tests, and missing coverage
of failure and security branches. Phase 0 captures the baseline and removes the
deterministic hazards that would make the later refactor unreliable.

## 2. Baseline

### 2.1 Inventory

| Area | Test files | Tests | Test LOC | Production LOC |
|---|---:|---:|---:|---:|
| Backend | 32 modules + `testsupport/` | 158 | 5,124 | 7,482 |
| Frontend | 31 + `tests/support/` | 128 | 2,709 | 8,381 |
| **Total** | **63 + support** | **286** | **7,833** | **15,863** |

Backend test counts by app: challenges 64, play 30, tone 10, users 52,
architecture 2. Frontend tests are split across entities, use cases, view
models, gateways, storage adapters, routing, and a compact route-shell suite.

### 2.2 Runtime

| Area | Plain tests | With coverage | Notes |
|---|---:|---:|---|
| Backend | ~9–11s | ~10.6s | Fast test password hasher; real `ffprobe` remains |
| Frontend | ~1.4s | ~2.1s | No browser process; Node test runner |

CI has a 10-minute timeout per job. Current runtimes fit, but backend feedback is
slower than needed for a suite of this size. Slow tests observed with
`manage.py test --durations`: `LocalSuperuserCommandTests` password-policy
loops, bundled demo import/validation, and admin import replacement. Those costs
come from real password hashing and `ffprobe`, not from useful business coverage.

### 2.3 Coverage

Coverage is report-only in Phase 0. No CI threshold is enforced yet.

| Area | Line | Branch | Combined/function |
|---|---:|---:|---:|
| Backend | 93.30% | 85.87% | 91.85% combined |
| Frontend | 97.01% | 87.73% | 98.05% functions |

Backend totals: 3,478 statements, 233 missed; 842 branches, 119 partial.
Frontend totals: all loaded source files included; `index.css` and generated
files are outside the measurement.

### 2.4 Lowest-coverage backend modules

| Module | Cover | Why it matters |
|---|---:|---|
| `challenges/forms.py` | 0% | Admin form path is not exercised |
| `challenges/serialization.py` | 40% | Media URL serialization has untested branches |
| `challenges/importer.py` | 73% | Compatibility import facade |
| `challenges/audio.py` | 80% | FFprobe fallback/timeout branches |
| `challenges/domain/challengePackage.py` | 80% | Package metadata invariants |
| `challenges/validation.py` | 80% | Remaining media path/MIME branches |
| `play/adapters/views.py` | 81% | View-layer error branches |
| `challenges/management/commands/validate_challenges.py` | 82% | CLI error output |
| `challenges/management/commands/seed_challenge_titles.py` | 83% | Placeholder seeding conflicts |
| `challenges/adapters/archives.py` | 83% | Remaining archive path variants |
| `users/domain/profileChanges.py` | 84% | Profile-change normalization branches |
| `challenges/adapters/repositories.py` | 84% | Repository error branches |

Protocol-only files (`InputBoundary.py`) report 0% because they are never
imported at runtime by the tests. They are noise and should be excluded or
treated as interface definitions in a later coverage configuration.

### 2.5 Lowest-coverage frontend modules

| Module | Line | Branch | Why it matters |
|---|---:|---:|---|
| `attemptStorage.ts` | 77.78% | 75.00% | Storage failure/clearing branches |
| `resultStorageService.ts` | 82.86% | 80.00% | Stored-result corruption branches |
| `startChallengeInteractor.ts` | 84.62% | 80.00% | Start/resume/restart branches |
| `claimChallengeResultInteractor.ts` | 85.23% | 72.73% | Claim idempotency/eligibility branch |
| `leaderboardGatewayApi.ts` | 86.89% | 60.00% | Leaderboard parsing and failure paths |
| `avatarCatalogApi.ts` | 88.28% | 81.25% | Catalog transport failures |
| `challengeDatePresenter.ts` | 88.89% | 100.00% | Date formatting branches |
| `profileGatewayApi.ts` | 90.48% | 85.71% | Profile/avatar transport failures |
| `submitToneInteractor.ts` | 92.42% | 85.71% | Tone orchestration branches |
| `advanceConversationInteractor.ts` | 92.86% | 88.89% | Conversation orchestration branches |

Frontend line coverage is strong. The gaps are concentrated in branch-heavy
presenter mapping, gateway failure paths, leaderboard loading, and claim/abort
behavior.

## 3. Clean Architecture test contract

Every test module belongs to exactly one tier. This is the rule that keeps the
suite aligned with the architecture.

| Tier | May depend on | Must not depend on | Asserts |
|---|---|---|---|
| Domain/entity | Domain types only | Django, React, fetch, adapters, fakes | Rules, invariants, state transitions |
| Interactor | Domain, ports, InputData/OutputData | Concrete presenters, controllers, repositories, gateways, Django, React | Output boundary success/failure, persisted port state |
| Presenter/view model | OutputData, display formatters | Interactors, gateways, HTTP, React | Response body/status, ViewModel |
| Gateway/storage | Ports, fetch/storage APIs | Interactors, presenters, React | Request shape, parsed response, error mapping |
| Slice | Real interactor + presenter + view model, fake driven ports | Real HTTP/DB/React | Critical wiring only |
| API/HTTP | Framework client, real DB | Mocked use-case internals | Status, JSON schema, CSRF, ownership, transactions |
| Component/route | Props/ViewModels, renderer | Gateways, interactors | User-visible state, roles/labels, fallback |
| E2E smoke | Real stack | — | Critical journey |

The repo’s existing documents already require isolated interactor tests with fake
ports and separate endpoint tests for adapter contracts. Slice tests are
additive; they do not replace tier tests.

### 3.1 File naming

- Backend: `test<Subject>.py`, where Subject is an entity, use case, adapter, or
  API feature. Avoid catch-all `tests.py` modules.
- Frontend: `<layer>-<subject>.test.mjs`; support files live under
  `tests/support/` and must not use the `.test.mjs` suffix.
- Shared helpers must not match Django’s `test*.py` discovery pattern.

### 3.2 Test data and doubles

- One shared recording output boundary, one in-memory repository set, one
  rollback-capable unit-of-work fake, one CSRF client helper.
- Fakes implement the same port protocol as production and return copies.
- No exact call-order assertions unless call order is the contract, such as CSRF
  before a mutation.
- No wall-clock access in unit tests; inject or freeze the clock.
- No real `ffprobe` in unit tests; keep one availability-guarded smoke test.

## 4. Risk-to-test matrix

Priority: P0 blocks release confidence; P1 should be closed before the next
feature expansion; P2 is quality or developer-experience work.

| ID | Risk | Current evidence | Gap | Priority | Target |
|---|---|---|---|---|---|
| R1 | Run state machine accepts or rejects the wrong transition | `users/testScores.py:90` covers one HTTP happy path; `play/testManageChallengeRun.py` covers start/resume/tone only | No interactor tests for `choose_response`, `continue_conversation`, `submit_action`; stale node, remaining choices, wrong stage | P0 | `play/testManageChallengeRun.py` |
| R2 | Completion persistence or recorder failure leaves inconsistent state | `manageChallengeRun/Interactor.py` 92%; recorder mapping at lines 215–220 untested | No failure/rollback test for recorder or UoW | P0 | `play/testManageChallengeRun.py` |
| R3 | A user can claim another user’s attempt or corrupt a score | `recordChallengeAttempt/Interactor.py` 85%; invalid UUID lines 44–51 and forbidden owner line 72 untested | No ownership, challenge mismatch, profile-missing, or conflict rollback tests | P0 | `play/testRecordChallengeAttempt.py` |
| R4 | Claim endpoint bypasses auth, CSRF, or transaction rules | `users/adapters/views.py` 94%; claim branches 157–173 partially covered | No 401/403/400/CSRF/rollback HTTP tests | P0 | `users/testScoreClaimApi.py` |
| R5 | Signup or session flow grants unintended privilege | `users/tests.py` covers CSRF, session rotation, inactive users | No `is_staff` injection, signup rotation, or login/logout cache-header tests | P1 | `users/testAuthApi.py` |
| R6 | Profile update leaks email or overwrites progress | `testProfileAPI.py` covers privacy and read-only progress; `profile.py` 80% | Missing domain invariants and email privacy after update | P1 | `users/testDomain.py`, `users/testProfileApi.py` |
| R7 | Content import leaves partial database or media state | Legacy “rollback” tests fail before media install; `mediaStore.py` 91% | No true install-failure rollback after DB save; brittle `Path.rename` test | P0 | `challenges/testImportChallengePackage.py`, `testChallengesAdapters.py` |
| R8 | Archive import can be abused | `archives.py` 82%; traversal/symlink/limits covered | Missing encrypted, duplicate/casefold, empty, top-level-file, reserved-name cases | P1 | `challenges/testChallengesAdapters.py` |
| R9 | Production validation misses unsafe media | `validation.py` 78% | Missing symlink, path escape, MIME, URL retrieval failure branches | P1 | `challenges/testValidation.py` |
| R10 | Tone vector load can clear data or batch incorrectly | `load_vectors.py` 91%; lines 137–147 untested | No clear-plus-failure rollback, batching, duplicate upsert, corrupt gzip | P1 | `tone/testTone.py` |
| R11 | Calendar dates drift across time zones or boundaries | Phase 0 freezes the existing endpoint tests | No DST, leap day, year rollover, or score-precedence tests | P1 | `challenges/testDomain.py`, `testBrowseChallenges.py` |
| R12 | Lost completion response loses a finished challenge | `completeChallengeInteractor.ts` recovery at lines 65–76 | No test reloads a completed run after submit failure | P1 | `challenge-complete.use-case.test.mjs` |
| R13 | Duplicate or concurrent claims corrupt results | `claimChallengeResultInteractor.ts` 96.59%; in-flight branch 52–54 untested | No idempotency, concurrency, or persistence-failure tests | P1 | `results-claim.use-case.test.mjs` |
| R14 | CSRF bootstrap failure or abort-after-resolve mutates UI incorrectly | Gateway branches partially covered | No failure/abort-after-resolve tests for results/attempt/auth | P1 | `*-gateways.test.mjs` |
| R15 | Route parsing rejects valid or accepts invalid slugs | `routes.test.mjs` passes; parser regex excludes encoded characters | No trailing-slash, encoded, non-ASCII, query/hash tests | P2 | `routes.test.mjs` |
| R16 | Accessibility or international formatting regresses | Some aria strings in `offline-layout` | No role/label/keyboard tests; fixed `en-CA`; no locale matrix | P2 | `components.test.mjs`, `entities-home.test.mjs` |
| R17 | Flaky or slow tests mask real failures | Phase 0 froze the existing calendar/home clock tests | Exact call-order assertions and real `ffprobe` remain | P1 | Phases 1–2 |
| R18 | Tests drift away from Clean Architecture | Legacy `tests.py`, discovered helpers, duplicate layer assertions | No architecture guard; mixed layers in several files | P1 | Phases 1–3 |
| R19 | Placeholder/demo history shows the wrong calendar state | `testDemoHistory.py` and `testSeedChallengeTitles.py` exist; placeholder endpoint test now freezes the clock | `seed_challenge_titles.py` 84%; no demo-pattern boundary or timezone tests | P2 | `challenges/testDomain.py`, `testCommands.py` |
| R20 | Leaderboard page or ranking display regresses | Leaderboard route and offline smoke coverage exist | `leaderboardGatewayApi.ts` 86.89%; no dedicated view-model/state suite | P2 | `home-view-model.test.mjs`, `home-gateways.test.mjs` |

### 4.1 Phase 1–2 progress

| Risk | Status | Evidence |
|---|---|---|
| R1 run transitions | Mitigated | `play/testManageChallengeRun.py` now covers choose, continue, and action paths |
| R2 completion persistence | Mitigated | Recorder failure and rollback tests use a snapshot-restoring UoW |
| R3 claim integrity | Mitigated | `play/testRecordChallengeAttempt.py` covers UUID, owner, mismatch, profile, conflict, and low replay |
| R4 claim HTTP security | Mitigated | `users/testScoreClaimApi.py` covers auth, CSRF, malformed input, ownership, and slug mismatch |
| R5 auth privilege/session | Mitigated | Signup rejects `is_staff`/`is_superuser` and rotates the anonymous session |
| R6 profile/avatar integrity | Mitigated | Real avatar model validation and leaderboard cap/order coverage |
| R7 import rollback | Mitigated | Real SQLite transaction rollback plus filesystem media-store rollback |
| R8 archive hardening | Mitigated | Encrypted, case-fold duplicate, empty, top-level, and reserved-name cases |
| R9 validation security | Mitigated for P1 | Blank transcript, MIME mismatch, missing MEDIA_ROOT, symlink, and URL-404 cases |
| R10 tone loader | Mitigated | Batching, duplicate upsert, corrupt gzip, non-numeric values, and clear rollback |
| R11 calendar boundaries | Mitigated | DST, leap day, year rollover, and Toronto date tests added |
| R12 completion recovery | Mitigated | Lost response and failed recovery tests added |
| R13 claim idempotency/abort | Mitigated | Persistence failure and abort-after-response tests added |
| R14 gateway CSRF/abort | Mitigated | Attempt, claim, leaderboard, and profile transport failures covered |
| R15 route edges | Mitigated | Trailing slash, encoded slug, and malformed encoding tests added |
| R16 accessibility/fallback | Partially mitigated | Avatar fallback and decorative-image semantics covered |
| R17 flaky/slow tests | Mitigated | Fast test password hasher cut backend runtime from ~48s to ~8s |
| R18 architecture drift | Mitigated for P1 | Legacy suites split; backend import guard in place |

No P0/P1 risks remain open. The remaining work is P2: deeper validation/archive
branches, broader frontend flow/accessibility coverage, frontend architecture
guard, coverage thresholds, and documentation consistency.

## 5. Phase 0 changes

### 5.1 Coverage tooling

- Added `coverage==7.18.0` to `backend/requirements.txt`.
- Added `[tool.coverage.run]` and `[tool.coverage.report]` to
  `backend/pyproject.toml`. Coverage is branch-aware, omits migrations and test
  modules, and has no `fail_under`.
- Added `npm run test:coverage` to `frontend/package.json` using Node’s built-in
  `--experimental-test-coverage`.
- CI now runs tests through coverage and prints the report. Coverage does not
  fail the build yet.
- Added coverage artifacts to `.gitignore`.

### 5.2 Determinism fixes

- `frontend/tests/home-view-model.test.mjs`
  - Freezes `Date` with Node mock timers instead of calling the live clock.
  - Asserts an exact date label, so the test no longer depends on the day it
    runs.
  - Replaces the tautological `homeReferenceDate === calendarToday()` assertion
    with a fixed-date assertion that proves the challenge date is ignored.
- `backend/challenges/testBrowseChallenges.py`
  - Freezes `challenges.domain.calendarClock.datetime` for the calendar endpoint
    tests.
  - The guest test now has an explicit “today” and cannot flip between `missed`
    and `available` depending on the wall clock.
  - Added a boundary test proving a challenge on the calendar’s today is
    `available`.
  - After merging `origin/main`, the new placeholder/demo endpoint test uses the
    same frozen clock so it cannot flip between `upcoming` and `completed` based
    on the run date.

### 5.3 Explicitly not changed in Phase 0

- Phase 0 deleted no tests and changed no production behavior.
- The merge of `origin/main` added backend tests for demo history and challenge
  title seeding, and upstream consolidated the frontend offline-layout suite;
  those changes are not Phase 0 deletions.
- No shared harness extraction yet; that is Phase 1.
- No rewrite of exact call-order assertions; they are recorded in R17 and
  deferred to Phase 2.
- No coverage threshold enforcement.
- No component-testing dependency such as jsdom or Testing Library.

### 5.4 Phase 1–2 changes

- Moved backend fixtures to `backend/testsupport/` and added a fast test password
  runner there. `testSupport.py`/`testUrls.py` no longer match Django discovery.
- Added `frontend/tests/support/` fixtures, recording output, session-store, and
  session-storage helpers; migrated the challenge/results and storage tests.
- Added run transition coverage: `choose_response`, `continue_conversation`, and
  `submit_action`, including invalid choices, stale turns, wrong stages,
  ownership, recorder failures, and rollback.
- Added claim coverage: invalid UUIDs, forbidden owners, challenge mismatch,
  missing profile rollback, profile-save rollback, conflict rollback, and lower
  replay best-score preservation.
- Added claim API security coverage for authentication, CSRF, malformed input,
  ownership, and challenge mismatch.
- Added auth/profile safety coverage: signup privilege rejection, signup session
  rotation, leaderboard cap/order, and real avatar model validation.
- Added frontend completion-recovery, claim persistence, abort-after-response,
  and route edge tests. Route parsing now accepts trailing slashes and encoded
  slugs.
- Added a Clean Architecture import guard in `backend/testArchitecture.py`.

### 5.5 Phase 3 changes

- Added `challenges/testCalendarClock.py` for Toronto date conversion, DST
  transitions, leap day, and year rollover.
- Added leap-February coverage to the calendar interactor.
- Added frontend `calendarToday` DST/leap/year tests.
- Added avatar fallback and decorative-image accessibility coverage to the
  offline-render suite.
- Hardened import rollback, validation symlink/URL failures, tone `--clear`
  rollback, and claim CSRF transport coverage.

### 5.6 P0/P1 closure changes

- Added a real SQLite transaction rollback test for media-install failure.
- Added archive security cases for encrypted, case-fold duplicate, empty,
  top-level-file, and reserved-name entries.
- Added validation blank-transcript, MIME-mismatch, and missing-MEDIA_ROOT
  branches.
- Added tone-loader batching/duplicate-upsert, corrupt-gzip, non-numeric, and
  clear-rollback cases.
- Added compact domain invariant tables for Run, Attempt, StarRules,
  AnswerMatching, Challenge, ConversationNode, package metadata, and Profile.
- Split legacy `challenges/tests.py`, `users/tests.py`, `play/tests.py`, and
  `tone/tests.py` into focused modules.
- Added frontend presenter slice tests, attempt/claim CSRF failures, leaderboard
  and profile abort propagation, and streak edge cases.

## 6. Decisions

| Decision | Choice | Rationale |
|---|---|---|
| Coverage enforcement | Report-only | Establish a trustworthy baseline before thresholds |
| Coverage tooling | `coverage.py` backend, Node built-in frontend | No extra frontend dependency |
| Test organization | Per-use-case/per-layer modules | Preserves CA boundaries and failure localization |
| Slice tests | Additive later | Critical wiring only, not a replacement for tier tests |
| Production testability seams | Test runner and route parsing only | Fast hasher stays test-only; route fix accepts encoded/trailing slugs |
| Component testing | Deferred | Needs a dependency decision; keep SSR route smoke for now |
| Helper modules | Moved to `testsupport/` and `tests/support/` | Keeps helpers out of discovery |
| File-count reduction | Not a goal | LOC and duplication reduction matter, not fewer files |

## 7. Phase 0 exit criteria

- [x] Baseline test counts, runtime, LOC, and coverage recorded.
- [x] Report-only coverage configured for backend and frontend.
- [x] CI reports coverage without enforcing a threshold.
- [x] Risk-to-test matrix documented.
- [x] Live-clock time bombs fixed in home and calendar endpoint tests.
- [x] Tautological home reference date assertion replaced.
- [x] No test deletions and no production behavior changes.
- [x] Deferred hazards recorded for later phases.

## 8. Remaining work (P2)

1. Add the remaining archive path-control/trailing-character branches and
   validation path-escape/database-inspection branches.
2. Add frontend flow-hook tests and broader component-level accessibility
   coverage.
3. Add a frontend architecture import guard.
4. Move from report-only coverage to critical-module branch thresholds and
   runtime budgets.
5. Resolve the API docs mismatch for missing numeric profiles.
6. Replace the remaining exact call-order/private assertions in
   `testImportChallengePackage.py`, `testProfileUseCases.py`, and the
   offline-layout renderer.
7. Inject the audio probe so unit tests do not spawn real `ffprobe`.

The suite is now materially faster (backend ~8s) and all P0/P1 risks are
covered.

## 9. Commands

From the repository root:

```bash
# Backend tests with coverage
(cd backend && .venv/bin/python -m coverage run manage.py test --noinput)
(cd backend && .venv/bin/python -m coverage report)

# Frontend tests with coverage
(cd frontend && npm run test:coverage)

# Plain test runs
(cd backend && .venv/bin/python manage.py test --noinput)
(cd frontend && npm test)

# Slowest backend tests
(cd backend && .venv/bin/python manage.py test --noinput --durations 20)
```

Coverage data files (`.coverage`, `htmlcov/`, `frontend/coverage/`) are ignored.

## 10. Review rules

- Every new test must state its CA tier.
- Interactor tests use fake ports and do not import concrete adapters.
- Presenter and view-model tests do not import interactors.
- Gateway tests do not import interactors or presenters.
- API tests do not mock use-case internals.
- No test reads the wall clock, locale, or real `ffprobe` unless it is a tagged
  smoke test.
- A duplicate test may be deleted only after a replacement at the canonical layer
  passes and the risk matrix confirms no lost coverage.
- Test-only changes should not be mixed with production behavior changes.

## 11. Known deferred issues

- Exact call-order and private-internal assertions remain in
  `challenges/testImportChallengePackage.py`, `users/testProfileUseCases.py`,
  and the offline-layout renderer.
- Remaining archive path-control/trailing-character branches and validation
  path-escape/database-inspection branches are P2.
- Frontend flow hooks and broader accessibility coverage remain P2.
- The frontend architecture import guard is not implemented yet.
- Coverage thresholds and runtime budgets are report-only.
- `docs/API_ENDPOINTS.md` still promises JSON for a missing numeric profile while
  the endpoint returns HTML.
- Backend runtime is now dominated by bundled package imports and real `ffprobe`
  calls, not password hashing.
- `docs/API_ENDPOINTS.md` promises a JSON `detail` for a missing numeric profile,
  while the endpoint and tests return Django HTML 404.
- Frontend offline-layout builds and patches `app.tsx` at test time.

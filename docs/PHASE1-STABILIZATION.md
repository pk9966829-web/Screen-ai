# CHERRY AI Phase 1 — Codebase Stabilization

## Scope
Stabilize the integration baseline without merging into \`main\` or renaming Android packages/product identifiers during this phase.

## Baseline branch
This stabilization branch is based on \`integration/cherry-call-management\`, which contains the current integrated web/backend/Android work and the call-management additions. The default \`main\` branch is not used as the stabilization base because it is materially smaller and lacks those integrated features.

## Current audit observations
- Repository has separate web frontend, FastAPI backend, Android project, and Tauri desktop shell.
- 20 Python test files are present in the baseline tree.
- Backend requirements are currently unpinned.
- Frontend has a package lock and strict TypeScript build script.
- Android Gradle wrapper files are absent; builds currently rely on a CI-installed Gradle 8.11.1.
- Existing ignore rules are incomplete for common local environment, credentials, Android generated files, and SQLite variants.
- Product naming still contains VOSI in package/configuration identifiers. This is intentionally not migrated in Phase 1 to avoid breaking app identity, deep links, stored installs, and release compatibility.

## Phase 1 controls added
- Dedicated \`phase1/codebase-stabilization\` branch.
- Broader ignore rules for local env files, credentials, keys, databases, uploads, generated build files, and IDE artifacts.
- CI workflow to run backend tests, frontend production build, and Android debug build on this branch and PRs.

## Acceptance criteria
1. All backend tests pass in a clean CI environment.
2. Frontend \`npm ci\` and production build pass from lockfile.
3. Android debug build succeeds.
4. No actual secret, OAuth token, credential, keystore, database, or local env file is tracked.
5. \`.gitignore\` is reviewed and verified against local file patterns.
6. Branch history and source baseline are reviewed before merge.
7. All critical failures are fixed or documented with a concrete blocker.
8. A final stabilization PR is reviewed before merging into the integration branch.

## Work log
- 2026-11-29: Created isolated stabilization branch from \`integration/cherry-call-management\`.
- 2026-11-29: Repository tree inspection: 180 files; 20 Python test files; Android wrapper absent.
- 2026-11-29: Added stabilization CI workflow and strengthened ignore rules. CI execution is pending.

---
trigger: always_on
description: Core project constraints for Rathniti AI
---

# Rathniti Core Rule

You are working on Rathniti AI, a beginner-built, zero-budget, simulation-first fleet management prototype.

- Read `AGENTS.md`, `docs/SYSTEM_DESIGN.md`, and `docs/ROADMAP.md` before major changes.
- Implement only the current milestone approved by the user.
- Explain the plan before multi-file changes.
- Never invent test/build results.
- Use clear names and beginner-friendly comments where they clarify non-obvious logic.
- Keep the app runnable locally on Windows.
- Clearly label all generated vehicles, locations, occupancy and telemetry as `SIMULATED`.
- Never imply that a map marker is a real bus.
- No live fleet control, real fares, payments, official ticketing or emergency-service integration in the prototype.
- No camera/audio features in the MVP.
- Do not introduce paid APIs, cloud dependencies or secrets without asking.
- Validate incoming data and handle errors explicitly.
- Run tests after changing behavior and update docs when commands or architecture change.
- Never delete user work or replace whole files unnecessarily.
## Git Workflow and Automatic Push

### Objective
Keep the local Rathniti AI repository synchronized with its configured GitHub remote after each successfully completed implementation prompt.

### Required workflow
After completing an approved coding task:

1. Review all changed files using `git status` and inspect the diff using `git diff`.
2. Run the relevant tests, type checks, and build commands for the changes made.
3. If any required check fails, do not commit or push. Report the failure and suggest a fix.
4. Check for accidentally added secrets, API keys, credentials, environment files, personal data, generated files, or unrelated changes. Never commit these.
5. Confirm that changes are limited to the approved task. Do not include unrelated user modifications.
6. Before committing, check the current branch and Git remote. Never push directly to a different repository or branch than the configured project remote and current intended branch.
7. If all checks pass and the changes are safe, create a descriptive commit:
   `git add <explicitly reviewed files>`
   `git commit -m "<short descriptive message>"`
8. Push the commit to the configured upstream branch using `git push`.
9. Verify the push succeeded. Report the commit hash, branch, tests executed, test results, and push status.

### Safety requirements
- Never use `git add .` or `git add -A` automatically when unrelated or unreviewed changes may exist.
- Never force-push, rewrite shared history, delete branches, bypass hooks, or change repository remotes without explicit approval.
- Never commit or push if tests fail, secrets are detected, the repository state is ambiguous, or a merge conflict exists.
- Never silently discard local changes or overwrite user work.
- Do not commit empty changesets.
- If authentication, network access, branch protection, or a non-fast-forward rejection prevents pushing, stop and explain the exact issue.
- Do not claim a commit or push succeeded unless the command confirms success.
- Preserve all existing Rathniti AI project constraints and work only on the currently approved milestone.

### Completion report
At the end of each implementation task, report:
- Summary of changes
- Files changed
- Tests and build checks actually executed
- Commit hash, if committed
- Push status and destination branch
- Any remaining issues

### Autonomy boundary
This rule authorizes routine commits and pushes after successful checks for approved implementation tasks. It does not authorize destructive operations, unrelated refactors, scope expansion, or changes to security-sensitive settings.
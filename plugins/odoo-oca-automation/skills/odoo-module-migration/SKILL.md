---
name: odoo-module-migration
description: Migrate an OCA/Odoo module (in an OCA repository, a company fork of one, or an own addons repository, standalone or as a submodule of a dev workspace) from one Odoo version to the next (for example 18.0 to 19.0, or 19.0 to the next version 20.0) following the OCA migration process (claim on the migration issue, branch from the target version, bring the commit history with oca-port (mandatory), pre-commit commit, adapt code to the target API, bump version, regenerate README, run tests, open the MIG PR). Use whenever the user asks to migrate, port a module to a new version, 'make module X work on 20.0', or an automation iterates over not-yet-migrated modules. Follows odoo-task-core and ends with odoo-security-review.
---

# Odoo module migration

Follow `odoo-task-core` first. Required arguments: `source_version`, `version` (target), `repo`,
`module`. Task name: `module-migration`. Logs and findings are filed under the target version.

A migration is mechanical in its skeleton and judgemental in its middle. The skeleton (branch,
history, pre-commit, version bump, PR) is in `references/migration-process.md`; follow it
literally, because reviewers in OCA repos expect that exact commit shape and reject PRs that
squash history. The middle (adapting the code) uses `references/version-changes.md` plus the
module's own tests and your reading of the target-version core. The history step always uses
`oca-port`; there is no manual alternative.

## 1. Preflight (every mode)

1. Migration issue: `migration_issue` when given, otherwise
   `gh issue list --repo <github> --search "Migration to version <target> in:title"` (a company
   fork or own repository often has none: then there is no issue to reference or claim). Read
   it: is the module listed, already claimed, or already migrated? Also
   `gh pr list --repo <github> --state all --search "[MIG] <module> in:title"`. An open or merged
   `[MIG]` PR in `github` means stop with status `skipped` and a log line pointing to it. A stale
   one (no activity for months, conflicts) is noted; you may still proceed in draft/full but the
   PR body must reference it and offer to supersede. When `github` is a fork, run the same PR
   search in its parent and in `source_github` (read-only, odoo-task-core section 6.4): a
   merged migration there is usually the better base (port its history instead, with
   `source_github` set to it, or ask the caller); an open one is referenced in the PR body.
2. Dependencies: every module in `depends` must be installable on the target branch (in the same
   repo or in another OCA repo / core). In a workspace with an Odoo config, the target-version
   `addons_path` that `find-odoo` reports shows what is available locally; an open `[MIG]` PR of
   a dependency can be pulled in temporarily through `test-requirements.txt` as OCA does. A missing dependency is a `blocked` log entry naming the
   dependency and the repo where its migration is pending; in `plan` mode it becomes the first item
   of the plan.
3. Target-version core differences: for the Odoo core modules the module inherits from, skim the
   target `odoo/addons/<core module>` for renamed fields/methods the module touches (`git grep`
   each overridden method name in the core checkout, which `find-odoo` locates in a workspace,
   or the GitHub web view when no core checkout exists).

## 2. Plan mode

Write `<stamp>_migration-plan.md` in the log folder (`no-pr`): preflight findings, dependency
status, the list of changes expected per file (from `version-changes.md` greps over the source
module), estimated risk, test situation, the bot and Weblate commits of the source history
that the squash rules would report (`odoo-task-core/references/oca-conventions.md`; report
only), and the exact commands of the skeleton. No branch, no
clone writes beyond `work_root` if a clone is needed to grep; reuse an existing checkout found by
`find-checkout` and read the branches with `git show`/`git grep` without switching.

## 3. Draft and full modes

Execute `references/migration-process.md`. Key judgement points:

- **oca-port is mandatory.** The history is brought over only with
  `oca-port SOURCE/<source> UPSTREAM/<target> <module> --destination <target>-mig-<module>`
  (`SOURCE` = `UPSTREAM` unless `source_github` differs from `github`)
  (recipe in `references/migration-process.md` section 2). No `git format-patch | git am`, no
  copying the module folder: oca-port is how OCA tooling later recognises which source PRs the
  migration already contains, and a hand-made history makes every one of them show up as
  unported. If oca-port cannot be installed or run, stop with `blocked`
  (`oca-port unavailable: <error>`). Run its read-only check first and keep the output in the log;
  it must report the module as migratable (`"process": "migrate"`), otherwise stop with `skipped`
  (already on the target, or blacklisted with the reason oca-port prints).
- **Pre-commit commit first.** oca-port runs `pre-commit run -a` right after applying the history
  and commits the result as `[IMP] <module>: pre-commit auto fixes`. Check that commit contains
  nothing else. If pre-commit could not run (no Python or hooks failed to install), note it as
  blocked and skip to code changes, leaving the pre-commit commit for a human.
- **Code adaptation.** Work version by version if jumping more than one (18 to 20 means
  applying the 19 list, then the 20 list). Grep the module for every removed API in the lists
  and fix each; keep behaviour, do not improve features in a `[MIG]` commit (log improvement
  ideas under **Follow-ups** for `odoo-module-improvement`).
- **Migration scripts.** Remove `migrations/<old versions>/`. Add `migrations/<target>.1.0.0/`
  only if the target core renamed something the module stored data in.
- **Tests.** Run the module tests with the workspace's Odoo of the target version and fix
  failures (odoo-task-core section 6.3: `find-odoo`, the project's own config and test
  conventions first, a generic `odoo-bin` or docker run only when the workspace has none). If no
  Odoo of the target version can run, say so in the log and in the PR body ("tests not run
  locally; relying on CI").
- **README.** Update `readme/` fragments if the behaviour differs; add yourself/the automation
  owner to `CONTRIBUTORS.rst`; regenerate `README.rst` via pre-commit or `oca-gen-addon-readme`.
- **Commit** `[MIG] <module>: Migration to <target>` with all adaptation changes.
- **Squash candidates: report, never squash.** Before the PR, check the branch
  (`git log --format='%h|%an|%s' UPSTREAM/<target>..<branch>`) against the squash rules in
  `odoo-task-core/references/oca-conventions.md` ("Squash rules", from the OCA wiki "Merge
  commits in pull requests"): bot commits and Weblate commits (same translator and language)
  in the brought-over history, and any extra adaptation commit of your own that belongs in the
  `[MIG]` commit. Do **not** run `git rebase -i`, `--fixup`/`--autosquash` or a force-push to
  apply them, and do not reword or drop history commits. List each candidate on one line (short
  SHA, subject, target, reorder caveat) in the log's **Outcome** and in the final message to
  the user, with "squash candidates: 0" when there are none. The user decides whether to squash.
- **PR** in `github`: draft mode opens a draft PR; full mode opens it ready for review and,
  when there is a migration issue (preflight step 1), comments on it ("Working on <module>:
  <pr url>") if the module was unclaimed. Never claim on an issue outside `github` and
  `migration_issue`. PR body from
  `references/migration-process.md`; a draft PR never contains `@` mentions (odoo-task-core
  section 6). Link the PR with its issues as odoo-task-core 6.4 says: `Part of` the migration
  issue in the body (or, for a private migration issue and a public PR, only the claim
  comment), and `tracker-link` when the run has a `tracker_issue`.

- **Continuing an existing PR** (a fix round or review feedback on the migration PR): read
  our own pending review on it first and address its comments by the commit rules above: a
  new commit on top, reported as a squash candidate into the `[MIG]` commit, never a rewrite
  or force-push. Right after the push, delete each comment the pushed head resolves. When every comment is resolved, delete the whole review (odoo-task-core 6.5).
  Plan mode lists them instead.

Stop with `blocked` instead of guessing when: the module depends on core features removed in the
target (no replacement), the data model must change beyond renames, or JS must be rewritten from
legacy widgets to OWL with no equivalent component. Deliver what is safe (history + pre-commit
commit pushed, draft PR with a checklist of what is left) and describe the gap.

## 4. Log and hand-off

Log **Actions** with each command group and the resulting commit SHAs, PR URL, migration issue
comment URL. Move the log folder from `local-<branch>` to `pr-<n>` once the PR exists. Then run
`odoo-security-review` on the migrated module; introduced findings at `block_full_on_severity` or
above keep the PR a draft even in full mode.

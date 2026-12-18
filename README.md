# c4a8-odoo-plugins

Claude Code plugin marketplace for C4A8 Odoo development. This repository is the
**single authoritative source** for AI/agent tooling — agents, skills, and rule
packs used across the Odoo workspaces. AI tooling found anywhere else
(`c4a8-odoo/.github`, old workspace copies) is legacy; the one exception is
`.github/copilot-commit-message-instructions.md` in the dev-volume workspace.

## Install

In Claude Code:

```
/plugin marketplace add c4a8-odoo/llm-plugin
/plugin install odoo-development@c4a8-odoo-plugins
/plugin install odoo-oca-automation@c4a8-odoo-plugins
```

## Plugins

| Plugin | In marketplace | Purpose |
|---|---|---|
| `odoo-development` | yes | Odoo development, review, testing, documentation, and migration agents/skills with per-version rule packs (16.0–19.0). |
| `odoo-oca-automation` | yes | Skills for OCA contribution work: PR reviews, module migrations, commit ports, module improvements, each closed by a local security review. Runnable interactively or from an automation. |
| `odoo-review` | no | Empty stub, reserved. |
| `test-plugin` | no | Smoke-test scaffolding for plugin loading. Not for daily use. |

## odoo-development contents

- **Agents**: `odoo` (development orchestrator), `odoo-migration` (version
  migration orchestrator), `odoo-pr-commit-cleanup` (PR commit-history cleanup),
  `odoo-app-list` (sorts module technical names into the `*_modules.txt` lists).
- **Skills**: `odoo-coding`, `odoo-coding-review`, `odoo-documentation`,
  `odoo-migrate-module`, `odoo-module-scaffold`, `odoo-tests`,
  `odoo-tests-run-docker`, `odoo-tests-run-local`.
- **Rule packs**: `skills/odoo-coding-review/resources/code-rules-*.yaml`
  (cumulative per version) and
  `skills/odoo-migrate-module/resources/migration-rules-*.yaml` (per version hop).

## odoo-oca-automation contents

| Skill | What it does |
|---|---|
| `odoo-config` | Creates or updates `.odoo-automation.yml` in the working repository: tracker repository and project board, scope (repos, modules, versions, tasks), where PRs go and branches are pushed, version aliases, default mode and review policy, and how the workspace runs Odoo tests. Scans the workspace and submodules to propose the values. |
| `odoo-orchestrator` | Works the tracker project as a runner for one Odoo version, one issue at a time: runs the topmost AI Queue issue of its version with its task block and the human feedback, reports the result on the issue and hands it to Human Review. |
| `odoo-task-core` | Shared contract read first by every other skill: arguments, run modes, task log layout, OCA conventions, shared PR-review frame, mandatory closing security review. |
| `odoo-pr-review` | Structural PR review: commit messages and PR title, one change per commit/PR, manifest, CI pipeline, style beyond pre-commit, README fragments. |
| `odoo-code-review` | Functional PR review: does the change work, ORM/API correctness, access rights, migration scripts, whether the change has a test, fit with the OCA ecosystem. |
| `odoo-test-review` | Test review of a PR, by the standard OCA maintainers apply on 19.0: real flows instead of synthetic method calls, proof that a test fails without the change, no demo data, extend existing tests instead of bloating the suite, no lost tests or changed expectations in a migration, standard helpers, isolation from other modules. Recommends removing tests that add no value. |
| `odoo-module-migration` | Migrates a module to the next Odoo version following the OCA `[MIG]` process. |
| `odoo-commit-porting` | Forward-/backports commits or merged PRs between version branches (with `oca-port`, required); without `commits` it discovers unported work. |
| `odoo-module-improvement` | Fix, feature, tests, docs, performance, CI or hardening change on an existing module, with commit tag and bump-size recommendation. |
| `odoo-security-review` | Local-only security analysis of a module; runs last in every task (in a PR review just before the review is posted, which carries the introduced findings as comments). Never posts to GitHub itself. |

A plain "review this PR" runs `odoo-pr-review` first, then `odoo-code-review` on
the same head SHA, with a single security review before the one review is posted. A request about the
tests runs `odoo-test-review` alone; a full review that includes the tests adds
it as the last skill, which then posts the one combined review. The
orchestrator's review chain always includes it: PR review, then (when the
structure has no blocker) code review, then test review, before the issue goes
to **Human Review**. Every implementation run (improvement, migration, port)
that produced a PR is followed by a full self-review of that PR: PR, code and
test review, always in `plan` mode (nothing posted on GitHub), whose verdict and
fix list go into the run report on the issue. Blockers it finds are fixed by the
same implementation skill on the same PR and reviewed again, at most two rounds;
what remains goes to the human. When an implementation run pushes to a PR that
has our own pending (draft) review, it treats the review's comments as work. It
first saves them in the task log. After the push, it deletes each comment the new
head resolves, and the whole pending review once nothing is left. Comments it
could not resolve stay, with the reason in the run report.

In a `[MIG]` review, only findings that concern the new version go into the
review. Issues the module already has on the source version become tracker
issues in **New** instead, each with a task block that runs the fix on the
source version (`odoo-module-improvement`, referencing the migration PR) once a
human queues it.

### Arguments

Skills take `key=value` arguments. What the caller leaves out comes from the
optional project configuration (below); nothing else is inferred.

- Task inputs: `mode`, `version`, `repo`, `github` (repository of the PR; default
  `OCA/<repo>`, may be a company fork or an own repository), `module`, `pr`,
  `source_version`, `source_github` (where the history to migrate or port comes
  from; default `github`), `commits` (`sha,sha` or `pr:<n>`), `issue`, `task`,
  `tracker_issue` (the tracker issue a run works on), `related_pr` (PR to reference),
  `migration_issue`, `workdir` (an existing checkout of the repo in the workspace,
  submodules included, is reused first, or a worktree of it when it has
  uncommitted files; new clones go to `work/<repo>`).
- Policy inputs (safe defaults): `fork` (repository to push branches to; equal
  to `github` to open PRs inside the repository itself), `fork_owner`
  (authenticated `gh` user), `odoo_config`,
  `allow_approve` (`false`), `allow_request_changes` (`false`),
  `block_full_on_severity` (`high`), `security_min_severity` (`medium`),
  `log_root` (`logs`), `security_root` (`security`),
  `work_root` (`work`). Roots inside a git checkout are added to its
  `.git/info/exclude`, so they never show in its `git status`.

Each skill names its required inputs; a missing one is asked for once
(interactive) or ends the run as `blocked` (non-interactive).

Example:

```
/odoo-oca-automation:odoo-code-review mode=draft version=19.0 repo=partner-contact pr=1234
/odoo-oca-automation:odoo-test-review mode=plan version=19.0 repo=contract pr=1637
```

### Project configuration

`/odoo-oca-automation:odoo-config` writes `.odoo-automation.yml` at the root of
the working repository (the outermost superproject in a dev workspace), after
scanning its checkouts and Odoo setup and asking what it cannot decide. Every
task reads it through `odoo-task-core` (`automation.py config-show`):

- explicit arguments > scope entry > `defaults` > built-in defaults;
- with a `scope` key, discovery jobs (runs that look for work themselves, such
  as batch migrations or porting discovery) only touch the listed repositories,
  modules, versions and task types (non-interactive runs outside it end as
  `skipped`; interactive ones ask once); work that is given, every tracker
  issue, a named PR or a named module, is never limited by the scope;
- `versions` defines aliases, so `version=next source_version=current` works;
- `workspace` holds `odoo_bin`, `odoo_config`, `test_database`, `test_args`,
  `commit_rules`, `pr_template` and `notes`; never secrets.

The format, with every key explained:
`skills/odoo-config/assets/odoo-automation.template.yml`.

### Tracker and orchestrator

Work that waits for a human or for the AI lives as issues in a tracker repository
(`tracker` in the configuration), staged on a GitHub project:

```
New ──human──▶ AI Queue ──orchestrator──▶ AI Working ──run ends──▶ Human Review ──human──▶ Waiting
 ▲                  ▲                                                │  ▲                   │
 │                  └─────────── human: feedback, next step ─────────┘  └── orchestrator: ──┘
 issues from people and task skills                                  a person responded on a linked PR

Human Review ──human: no more work──▶ Done
```

- Every issue starts in **New**. A human reviews it, comments, adjusts its task
  block (skill, arguments, mode) and moves it to **AI Queue**.
- `/odoo-oca-automation:odoo-orchestrator version=19.0` is a runner for one
  Odoo version: it takes the topmost **AI Queue** item of that version (the
  `version=` in the task block), moves it to **AI Working**, runs the task skill with the human comments since
  the last run, posts a run report (result links, questions, proposed next step)
  and moves it to **Human Review**. At most one issue per version is in **AI
  Working**, guarded by a local lock per version and a re-check on the board;
  runners of different versions work in parallel, and issues without a version
  go to the runner started with `triage=true` (default: the `current` version).
  A runner ignores the issues of every other version: it never claims,
  comments on, moves or syncs them. Every issue it runs is in scope: the
  configuration's `scope` is not checked for tracker issues. Every PR a run
  opens is linked with its issue: `Closes`/`Part of` for public issues, and
  for tracker issues from the issue side (`tracker-link`), so a public PR
  never shows an internal link.
  `runs=all` keeps going until its version's queue is empty.
- In **Human Review** the human answers or reviews the result (branch, draft PR,
  pending review, plan) and moves the issue back to **AI Queue** for the next
  step, to **Waiting** when the next step depends on the PR's reviewers, or to
  **Done**. The AI never moves anything to Done and never raises the mode
  above `draft` on its own.
- In **Waiting** the runner of the issue's version watches its linked PRs
  (`tracker-watch`): when a person (not a bot, not the automation's account)
  comments or reviews, it notes the feedback as links on the issue and moves it
  back to **Human Review**; the human queues the next step, and that run gets
  the feedback links. When no linked PR is open any more, it goes back to
  **Human Review** as well.
- An issue related to an existing PR (a review issue, a task block with
  `pr=` or `related_pr=`, a PR linked by a run) is labelled `todo:link_pr`:
  a human links the PR in the issue's Development section and removes the
  label.
- Task skills create issues for work they find but must not do in the same
  run, such as the source-version issues of a migration review. Every new
  issue is labelled: `version:`, `task:` and `repo:` from its task block (or
  `needs-triage`), `origin:` for the run that found it, a kind label (`bug`,
  `enhancement`, `documentation`, `tests`, `refactor`) and `severity:` for
  findings. The triage runner swaps `needs-triage` for the labels of the task
  block it writes.
- Reviews create issues at once only for new findings. A topic the PR's
  discussion already raises is recorded on the review's issue instead
  (`tracker-defer`, label `todo:deferred`). Once the PR is merged, the runner
  (`tracker-deferred`) checks each such topic and creates an issue only when
  the merged PR left it open. A PR closed without merge creates no issues;
  its topics are listed on the issue for a human.
- Security findings become issues labelled `security` only when the tracker
  repository is private or internal; with a public tracker they stay local.
  In a PR review, a finding the PR introduces is a comment of the review
  (worded safely), not an issue; a finding the PR did not cause becomes an
  issue unless one exists already (for a `[MIG]` PR, on the source version).

### Workspaces

The skills work in a plain clone of one repository and in a dev workspace that
holds the Odoo server, enterprise and addons repositories as (nested) git
submodules, with its own Odoo config, launch files and scripts. In such a
workspace they reuse what is there:

- `find-checkout` finds the module's repository among all submodules, also when
  its remote is a company fork under another name (`acme/module-oca-crm` for
  `OCA/crm`), and prints the remote to add when one is missing.
- `find-odoo` finds `odoo-bin`, its version, the Odoo config with its
  `addons_path`, and the project files (launch/task/settings, compose files,
  README) whose database and test conventions the skills then follow.
- PRs can go to the OCA repository (`github=OCA/crm`, push to your fork) or into
  a company fork (`github=acme/module-oca-crm fork=acme/module-oca-crm
  source_github=OCA/crm`). Comments, claims and reviews only ever happen in
  `github`.

Example, migrating a module inside a company fork from a dev workspace:

```
/odoo-oca-automation:odoo-module-migration mode=draft source_version=18.0 version=19.0 repo=crm github=acme/module-oca-crm fork=acme/module-oca-crm module=crm_lead_code
```

### Modes

| Mode | Allowed |
|---|---|
| `plan` (default) | Read-only; writes markdown under the log folder. |
| `draft` | Local edits, commits, push to the fork, **draft** PRs, **pending** reviews. |
| `full` | Submitted reviews, ready PRs, comments. Never merges; approves or requests changes only when `allow_approve` / `allow_request_changes` is set. An introduced security finding at or above `block_full_on_severity` downgrades the run to draft. |

### Outputs

- Task log: `logs/<version>/<repo>/<module>/<pr>/<yyyy-mm-dd>_<HHMM>_<task>.md`
  (`<pr>` is `pr-<n>`, `local-<branch>` or `no-pr`).
- Security report next to the task log; findings at or above
  `security_min_severity` under `security/<version>/<repo>/<module>/`.
- Migration reviews: source-version issues as tracker issues in New.
- Helper: `skills/odoo-task-core/scripts/automation.py` (`log-init`,
  `log-finish`, `log-move`, `finding`, `find-checkout`, `find-odoo`, `exclude`,
  `config-show`, `scan-workspace`;
  Python 3 standard library only) with an `automation.ps1` wrapper for PowerShell.

Commits created with AI help carry an `Assisted-by:` trailer, not
`Co-Authored-By:`. Three layers enforce it: the skills say so; the plugin ships a
`PreToolUse` hook (`hooks/hooks.json`, `hooks/block-ai-coauthor.sh`; bash, grep and sed
only) that blocks any `git commit` whose message (`-m`, heredoc or `-F` file) credits an AI
with `Co-Authored-By:`; and `attribution.commit` in `.claude/settings.json` replaces Claude
Code's default `Co-Authored-By: Claude ...` trailer. Cloud sessions read only the
repository's committed `.claude/settings.json`, so for jobs in other repositories set
`attribution.commit` in `~/.claude/settings.json` or rely on the hook. The manifest version is not bumped in PRs; the OCA bot bumps it
on merge (`ocabot merge patch|minor|major|nobump`). Repositories without the bot
follow their own habit, read from their merged PRs.

## Releasing changes

1. Bump the plugin `version` in `plugins/<name>/plugin.json` **and** its entry in
   both marketplace files, `.claude-plugin/marketplace.json` and
   `.github/plugin/marketplace.json` (keep all three identical; the two
   marketplace files are regular copies, not a symlink).
2. Bump `metadata.version` in both marketplace files when the marketplace itself
   changes (plugins added or removed).
3. Users pick the change up by updating the marketplace and reinstalling/updating
   the plugin in Claude Code.

`docs/legacy-odoo-development-skill.md` preserves the removed `odoo-development`
skill for reference — it documents the workspace conventions (module repo
layout, version policy, author string).

`docs/odoo-oca-automation-sources.md` lists the sources (OCA migration wiki pages,
OpenUpgrade, `odoo/odoo`) behind the `odoo-oca-automation` reference files and which
revision each was last checked against; use it when updating the skills.

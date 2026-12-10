---
name: odoo-config
description: Create, update, show or check the project configuration `.odoo-automation.yml` that the odoo-oca-automation skills read - the tracker repository whose issues hold the work and the GitHub project board that stages them (New, AI Queue, AI Working, Human Review, Waiting, Done; created on request), which repositories and modules automations may touch (scope), where PRs go (OCA or a company fork) and where branches are pushed, version aliases (current/next/previous), default mode and review policy, log/security/work roots, and how the workspace runs Odoo and its tests (odoo-bin, Odoo config, test database naming, commit rules, PR template). Scans the working repository first, submodules included, and proposes the values. Use when the user asks to set up, configure, initialise or change the Odoo/OCA automation for a repository or dev workspace, to add or remove repositories or modules from the automation scope, or to see which settings a run would use.
---

# Odoo automation configuration

This skill writes one file, `.odoo-automation.yml`, at the root of the working repository. The
task skills (`odoo-pr-review`, `odoo-code-review`, `odoo-test-review`, `odoo-module-migration`,
`odoo-commit-porting`, `odoo-module-improvement`, `odoo-security-review`) read it through
`odoo-task-core` section 2a: it fills in every input the caller leaves out and limits
discovery jobs (runs that look for work themselves, such as batch migrations or porting
discovery) to the repositories and modules listed under `scope`. Work that is given, a tracker
issue, a named PR or a named module, is never limited by it. Explicit task arguments always
win over it.

It is not a task skill: no run mode, no task log, no security review. It changes the configuration file and, only after the user agreed, the tracker
repository and its project (section 3a); it never commits or pushes.

`AUTOMATION` is the helper of `odoo-task-core`:
`python "${CLAUDE_PLUGIN_ROOT}/skills/odoo-task-core/scripts/automation.py"` when installed as a
plugin (odoo-task-core section 5). The file format, with every key explained, is
`assets/odoo-automation.template.yml`.

## Arguments

`key=value` tokens, all optional:

| key | meaning |
|---|---|
| `action` | `create`, `update`, `show` or `check`; default `create` when no file exists, else `update` |
| `path` | where the file goes; default the root of the outermost git repository around the current folder (the superproject of a dev workspace) |
| `repos` | comma-separated repositories to put in scope (names, `owner/repo` slugs or checkout paths); `all` for every addons repository found |
| `modules` | modules for the `repos` given; default `*` |
| `prs_to` | for repositories that are forks: `fork` (PRs inside the fork, branches pushed there) or `upstream` (PRs to the forked repository, e.g. OCA, from the fork) |
| `tracker` | `owner/repo` of the tracker repository (section 3a) |
| `project` | number of an existing project to use as the board |
| `create_project` | title of a project to create for the tracker (also needed to change GitHub in a non-interactive run) |
| any key of `defaults` or `versions` | value to write, e.g. `mode=draft`, `current=19.0` |

## 1. Locate

```bash
AUTOMATION config-show
```

`config` is the file in use (searched from the current folder upwards), or null; `target` is
where a new one goes. `action=show` prints the file and, for a repo and module the user names,
`AUTOMATION config-show --repo <repo> --module <module> --task <task> --version <version>`;
`action=check` runs `config-show --check` and reports errors and warnings. Both stop here.

## 2. Scan the workspace

```bash
AUTOMATION scan-workspace            # add --modules to list module names (large for odoo/enterprise)
AUTOMATION find-odoo
```

Read the project files `find-odoo` reports (editor launch/task/settings files, compose files,
Makefile, README, `CLAUDE.md`/`AGENTS.md`), and look for commit message rules
(`.github/*commit*`, `CONTRIBUTING*`) and PR body templates (`.github/pull_request_template.md`,
`**/*pr-body*.md`). From those, derive a proposal:

- **versions**: `current` from the version of the workspace's `odoo-bin` (or the branch most
  addons checkouts are on); `next` and `previous` one major version up and down.
- **workspace**: `odoo_bin` and `odoo_config` relative to the file; `test_database` from the
  naming the launch or test settings use (`db19_test_${input:module}` becomes
  `db19_test_{module}`, `{version_major}` where the number follows the version); `test_args`
  with the database host, port and user options those files pass; `commit_rules` and
  `pr_template` when found; one or two lines of `notes` for anything else the task skills must
  know (for example "OCA forks live under user/modules/oca/<repo>"). **Never copy a password,
  token or other secret** into the file, even when a project file contains one: name in `notes`
  where it comes from instead (Odoo config, `PGPASSWORD`, the launch file).
- **scope entries**, one per addons repository (`kind: addons`), never for the Odoo server or
  repositories without modules:
  - a checkout whose remote is a fork (`fork_of` not empty), e.g. `acme/module-oca-crm` forking
    `OCA/crm`: `repo` is the forked repository's name (`crm`). With `prs_to=fork`:
    `github` and `fork` are the fork; with `prs_to=upstream`: `github` is the forked repository
    and `fork` the company fork. `source_github` only when migrations should take their history
    from another repository than `github`.
  - a repository that forks nothing: `github` is its remote, `fork: "{github}"` when the team
    opens PRs inside it.
  - `path`: the checkout, relative to the file.
  - `merge_bot: false` when the repository's merged PRs bump the manifest version themselves
    and no `OCA-git-bot` commits exist (`git log <remote>/<branch> --author=OCA-git-bot -1`);
    `runboat_check: false` when recent PRs show no runboat check (`gh pr checks`). Set these in
    `defaults` when they hold for most entries, and override per entry otherwise.
  - `modules: ["*"]` unless the user names modules; `odoo_version` and `tasks` only when the
    user restricts them.
- **defaults**: `github_org` the owner most `github` values share; the rest stays at the
  template's safe values (`mode: plan`, `allow_approve: false`, `allow_request_changes: false`)
  unless the caller passed them.

## 3. Confirm with the user

Interactive session: ask what the scan cannot decide, in one `AskUserQuestion` call of up to
four questions, each standing on its own: which repositories go into `scope` (multi-select; group
them, e.g. "all 52 OCA forks", "own repositories", "none yet", when there are more than the
options allow), whether PRs for forks go into the fork or upstream, the default `mode`, and
whether the proposed versions are right. Skip a question the arguments already answer.

Non-interactive run: take only what the arguments give. Without `repos`, write `scope: []`
(nothing in scope) and list the proposed entries as commented-out YAML below it, so a person can
enable them; say so in the final message.

## 3a. Tracker repository and project board

The tracker (odoo-task-core section 2b) holds the work items as GitHub issues and stages them
on a GitHub project: **New**, **AI Queue**, **AI Working**, **Human Review**, **Waiting**, **Done**. The
`odoo-orchestrator` skill works the AI Queue from it: one runner per Odoo version, each running
one issue of its version at a time.

1. **Repository.** Unless `tracker=` was given, ask one question for the `owner/repo` that
   stores the issues. Build the options from the scan, in this order:
   - **this repository**: each GitHub remote of the working repository (`working_repo` in the
     `scan-workspace` output, `origin` first), labelled with its slug and visibility, e.g.
     "This repository: acme/dev-volume (internal)"; mark it recommended when it is private or
     internal. Using the working repository needs nothing new on GitHub except, possibly, a
     project;
   - **a new repository** `<owner of the working repository or github_org>/odoo-automation`;
   - **no tracker** (issues are not used; follow-ups stay in the task logs).
   Another existing repository is typed in through the question's free-text answer.
   Then check the chosen one:

   ```bash
   AUTOMATION tracker-check --tracker <owner/repo>
   ```

   - `repo` null: it does not exist (or is not visible). Ask whether to create it as a private
     repository; only on yes: `gh repo create <owner/repo> --private --description "Odoo automation tracker"`.
     An existing repository is never created or recreated.
   - `repo.visibility` public: warn that every issue, task argument and AI report becomes
     public and that security findings will not be filed there, and recommend a private or
     internal repository; continue only if the user insists.
   - `repo.has_issues` false: ask to enable issues (`gh repo edit <owner/repo> --enable-issues`).
2. **Project.** A separate question, asked whatever the answer to step 1 was (an existing
   repository usually only needs a project). Projects need the `project` token scope: when
   `token_has_project_scope` is false, ask the user to run `gh auth refresh -s project` (an
   interactive login only they can do) and run `tracker-check` again; if they decline, write
   the tracker with `project: 0` and say that issues will be created but not staged.
   Unless `project=` or `create_project=` was given, offer:
   - **create a new project** "Odoo automation" (title editable through the free-text answer),
     owned by the repository owner and linked to the repository; recommended when no project is
     linked yet;
   - **use an existing project**: one option per entry of `linked_projects` first, then of
     `owner_projects` (open projects of the same owner, not yet linked), with number and title;
     when there are more than the question allows, offer the linked ones and let the number be
     typed in;
   - **no project for now**.

   Then:

   ```bash
   # new project
   AUTOMATION tracker-setup --tracker <owner/repo> --create-title "<title>" --stages --view Pipeline
   # existing project: show what it lacks, ask before changing it, then fix it
   AUTOMATION tracker-check --tracker <owner/repo> --project <n>
   AUTOMATION tracker-setup --tracker <owner/repo> --project <n> [--link] --stages [--view Pipeline]
   ```

   `--create-title` creates the project under the repository owner (or `--owner`), links it to
   the repository, sets the Status options to the six stages and adds a board view. For an
   existing project, `--link` only when `project_info.linked` is false, `--stages` only when
   `missing_stages` is not empty; options already used by items are kept and the stages are
   added. Write the project number into the configuration.
3. Write the `tracker` section (template) with `github`, `project_owner` when it differs from
   the repository owner, `project`, and `stages` only when the user renamed them.
4. Tell the user what the API cannot set up and they may want in the project's **Workflows**
   settings: "Item closed" sets Done (on by default), "Auto-add to project" for the tracker
   repository with status New. Neither is required: `odoo-orchestrator` runs `tracker-sync`,
   which puts open issues without any Status into New and keeps Done and closed issues in
   step. **Backlog** (postponed) and **Out of Scope** (not for the AI) options, or any other
   the user adds, are fine: their issues are parked and the orchestrator never moves them. The
   user adds them by hand in the project's Status field when they want somewhere to park work.

Non-interactive: use `tracker=`, `project=` and `create_project=<title>` from the arguments
only; create or change nothing on GitHub without `create_project`, and never create the
repository.

## 4. Write

- `create`: start from `assets/odoo-automation.template.yml`, keep its comments, replace the
  values with the proposal, and replace the example scope entry with the real ones.
- `update`: keep every value and comment already in the file; add missing keys and new scope
  entries, change existing values only where the user or the arguments asked. Show the diff of
  the change in the final message.

Use the YAML subset the helper reads: block maps and lists, `["*"]`-style flow lists, quoted
versions (`"19.0"`), `#` comments; no anchors, multi-line strings or flow maps. Two spaces per
indentation level.

## 5. Check and report

```bash
AUTOMATION config-show --check
AUTOMATION config-show --repo <one scope entry> --discovery --candidates <one of its modules> --task module-migration --version next
```

Fix every error; mention warnings. The final message gives the file path, the number of scope
entries and modules, the values the user should double-check (versions, where PRs go, test
database), and notes that the file is not committed: commit it to share it with the team, or add
it to `.git/info/exclude` to keep it local.

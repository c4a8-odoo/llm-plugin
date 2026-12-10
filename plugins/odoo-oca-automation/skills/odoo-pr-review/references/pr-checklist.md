# PR structure checklist

Tick what applies; the class column says where to look hardest. B = blocker, S = should, N = nit.
Functional questions (does it work, is it the right approach, are the tests meaningful) are not
on this list; they belong to `odoo-code-review/references/review-checklist.md`.

## PR hygiene (all classes)

| check | level |
|---|---|
| Title `[<version>][TAG] module: summary`; base branch = version | S (B if wrong branch) |
| One logical change per PR; `[MIG]` PRs contain no new behaviour; an included bug fix is never commented on but tracked as a source-version tracker issue (task-core 9.7) | B |
| PR body explains the change and how to test; links the issue (`Closes #`, `Related to #`) or the migration issue (`Part of #`); ports say `Forward-port of #` / `Backport of #` | S |
| Not a duplicate of an open PR for the same module and topic (`gh pr list --search`) | S |
| Draft status matches the author's intent (a draft asking for review is fine; a ready PR with "WIP" in the title is not) | N |

## Commits

| check | level |
|---|---|
| Every commit `[TAG] module: short imperative summary`; tag matches the content (`[FIX]` for bug fixes, `[IMP]` for improvements, `[REF]` for behaviour-preserving refactors) | S |
| Module name in the commit matches the module touched; several modules listed comma-separated | S |
| Body says why, wrapped at 72 characters; no "fix review", "fixup", "wip", "update", merge commits | S |
| One logical change per commit; formatting-only changes in their own commit | S |
| Ports made with `oca-port`: source commits unchanged (author, date, message), adaptations in separate commits | S |
| No commit written for the PR (all except those copied unchanged by oca-port from the source branch) credits an AI assistant with `Co-Authored-By:`; AI help is credited only with `Assisted-by:` (scan: `odoo-pr-review` section 2a). Human co-authors in `Co-Authored-By:` are fine | B |
| No commits that the OCA squash rules (`oca-conventions.md`, wiki "Merge commits in pull requests") say to squash: own fix-ups, reverts, merge commits, extra `[MIG]` commits (S); bot and Weblate commits (N). Every one listed explicitly in the review summary with SHA, subject and target (`odoo-pr-review` section 2c); never squashed by the review | S |

## Manifest and metadata

| check | class | level |
|---|---|---|
| Manifest `version` untouched (the OCA bot bumps at merge; without the bot, the repository's habit, see oca-conventions); the review summary names the bump size for the merge command (patch/minor/major; nobump for README/CI only). A manual bump is a remark to revert, except when migration scripts need the folder name | FIX, IMP, REF | S |
| `[MIG]`: version `X.0.1.0.0`, `installable: True`, old `migrations/` folders removed | MIG | B |
| `[ADD]`: all manifest keys per OCA conventions (`name`, `summary`, `version`, `category`, `website` = repo URL, `author` includes "Odoo Community Association (OCA)", `license`, `depends`, `data`, `demo`, `development_status`, `maintainers`), icon, readme fragments, `security/`, `tests/` | ADD | B |
| `depends` minimal and complete (every `env[...]`, `_inherit`, xml `ref`, `inherit_id` has a dependency); every dependency installable on the target branch | all | S |
| `external_dependencies` declared for every non-Odoo import; the pip name is right | all | B |
| `assets` key used; no XML asset templates (15+) | all | S |
| `data` and `demo` lists match the files present; no stale or missing entries | all | S |
| `development_status` consistent with the change (`Beta` for new modules, not `Production/Stable`) | ADD | N |

## Build pipeline

| check | level |
|---|---|
| All checks reported (`gh pr checks`); a missing job (CI not triggered, runboat not started) is named in the review | S |
| pre-commit job green; if red: one comment asking to run `pre-commit run -a` locally, never a per-hook list | S |
| Test job green; if red: say which test fails, quote the one-line cause, and whether the PR introduced it (compare with the base branch's latest run) | B if the module's tests fail, S if an unrelated module fails on the branch |
| Runboat build exists and is green; UI changes get a reminder that a manual check on runboat is needed | S |
| Codecov: coverage drop only matters when the PR adds untested code | N |
| CI configuration changes (`.github/`, `.pre-commit-config.yaml`, `oca_dependencies.txt`, `test-requirements.txt`) justified in the PR body and limited to what the PR needs; a temporary `test-requirements.txt` pin to an unmerged PR is exempt and never mentioned (task-core 9.2) | S |
| `test-requirements.txt` / `oca_dependencies.txt` updated when a new external or OCA dependency was added | B |

## Coding style beyond pre-commit

| check | level |
|---|---|
| Python files start with the copyright and license header (`# Copyright <year> <author>` / `# License AGPL-3.0 or later ...`), no encoding line | S |
| Model files named after the model, one model per file; `_inherit` without `_name` unless a new model | S |
| XML ids follow the conventions (`view_<model>_<type>`, `action_<name>`, `menu_<name>`, `rule_<model>_<scope>`, `group_<name>`); one XML file per model or purpose under `views/`, `security/`, `data/` | S |
| User-facing strings wrapped in `_()`, lazy formatting (`_("x %s", y)`); `_logger`, never `print` | S |
| View syntax of the target version (no `attrs`/`states` in 17+, `<list>` not `<tree>` in 18+, `t-out` not `t-raw` in 15+, `t-esc` deprecated from 15) | B (install breaks) |
| JS files as ES modules (`/** @odoo-module **/` header and `*.esm.js` name in 15-17; header removed in 18+), no legacy `odoo.define` in 17+; assets globbed per module path, no third-party CDN URLs | S (B in 17+ for legacy define) |
| Tests under `tests/` with `__init__.py` imports; `TransactionCase`/`HttpCase` with `setUpClass`, `tracking_disable`, no `cr.commit`, no sleep; tours and `HttpCase` tagged `post_install -at_install` | S |
| Tests do not depend on demo data of undeclared modules; from 19.0 on, on no demo data at all (not loaded by default, not in OCA CI). The full test checks are `odoo-test-review/references/test-checklist.md` | S (B from 19.0) |
| No commented-out code, debugging leftovers (`pdb`, `print`, `console.log`), or unrelated whitespace churn | N |
| No `# noqa`, `# pylint: disable` or pre-commit `exclude` added without a one-line reason | S |

## Documentation and generated files

| check | level |
|---|---|
| `readme/DESCRIPTION.rst` describes what and why; `USAGE.rst`/`CONFIGURE.rst` updated when a user must do something new | S |
| `README.rst` and `static/description/index.html` regenerated (pre-commit does it in most repos; otherwise mention `oca-gen-addon-readme`) and consistent with the fragments | N |
| `readme/CONTRIBUTORS.rst` lists the author when the change is more than a typo | N |
| `ROADMAP.rst` lists known limitations introduced by the PR | N |
| `i18n/*.po` and `.pot` untouched (the bot regenerates after merge) | S |
| `migrations/<version>/` folder name matches the manifest version the scripts run for | B |

## Migration-specific (`[MIG]`)

Read the target version's guide first:
`https://github.com/OCA/maintainer-tools/wiki/Migration-to-version-<version>` (the base
branch, plus intermediate versions when the module skips one). Its process rules and "Tasks NOT
to do" are checked here; its technical "Tasks to do" are checked by `odoo-code-review`.

| check | level |
|---|---|
| PR title `[<version>][MIG] <module>: Migration to <version>`; head branch `<version>-mig-<module>` | S |
| Manifest `version` is `<version>.1.0.0` | B |
| Migration scripts of earlier versions removed (the module's `migrations/` folder) | B |
| `readme/CREDITS.rst` no longer credits past migrations financed by other companies | S |
| Copyright years in file headers **not** changed ("Copyright 2024" means "from 2024") | S |
| Original authors **not** changed or removed (manifest `author`, file headers, `CONTRIBUTORS.rst`; adding the migrator is fine) | B |
| Every other rule the target page adds to the process (new sections, new required steps) applied | S |
| History preserved (source commits brought over with `oca-port`, unchanged), not a squashed copy | B |
| Separate `[IMP] module: pre-commit auto fixes` commit (older PRs: `pre-commit stuff`, black/isort/prettier) before the `[MIG]` commit | S |
| Bot commits (README regeneration, `.pot`) and Weblate commits (same translator and language only) reported as squash candidates per the conventions' squash rules; source-history contributor commits never | N |
| `[MIG] module: Migration to <version>` is the last commit and contains only the migration | S |
| Dependencies exist on the target branch (each depend installable there, or pulled in temporarily from an unmerged PR, which is not mentioned) | B |
| Migration issue referenced (`Part of #...`) and the module claimed there | N |

## Things not to comment on

- Formatting that pre-commit will fix or already enforces.
- Personal style preferences without a convention behind them.
- Items already raised by another reviewer and still open.
- A temporary dependency on an unmerged PR (`test-requirements.txt` pin, `[DO NOT MERGE]`
  commit, "Depends on" link): the author removes it before merge (task-core 9.2).
- Whether the change works, is complete or is the right approach: that is `odoo-code-review`.

# odoo-oca-automation: sources for maintaining the skills

For people updating the plugin, not for the skills at run time. No skill references this
file; keep it that way, so agents running a skill do not read it.

## Migration knowledge (`odoo-module-migration/references/version-changes.md`)

The per-version tables are a static summary. Update them when you work on the plugin, not
during skill runs. Sources, in order of authority:

1. OCA migration guide, one wiki page per target version:
   `https://github.com/OCA/maintainer-tools/wiki/Migration-to-version-<X>.0`
   (sections "Tasks to do in the migration" and "Tasks NOT to do in the migration"). The guide
   covers framework changes, not data-model changes of core modules.
2. OpenUpgrade `upgrade_analysis.txt` files of the target version, for renamed or removed
   fields and models of core modules.
3. `odoo/odoo` at the target branch (`git grep` for the old API) and the Odoo release notes,
   for anything the guide does not list.

The review skills (`odoo-pr-review` section 2b, `odoo-code-review` section 3a) and the
migration skill (`migration-process.md`) still read the wiki page of the target version live
during a run. `version-changes.md` is their fallback and their list of grep patterns.

## Last checked

| target | source | revision checked | notes |
|---|---|---|---|
| 19.0 | wiki `Migration-to-version-19.0` | page as edited 2026-10-30 | code items of "Tasks to do" merged into the 18.0 -> 19.0 table |
| 20.0 | wiki `Migration-to-version-20.0` | not yet | table is a placeholder; fill it in once the guide fills up |
| 18.0 | wiki `Migration-to-version-18.0` | page as edited 2026-07-10 | 17.0 -> 18.0 table rebuilt from the guide on 2026-12-03 |
| 17.0 | wiki `Migration-to-version-17.0` | page as edited 2026-02-26 | 16.0 -> 17.0 table rebuilt from the guide on 2026-12-03 |
| 16.0 | wiki `Migration-to-version-16.0` | page as edited 2025-02-13 | 15.0 -> 16.0 table rebuilt from the guide on 2026-12-03 |
| 15.0 | wiki `Migration-to-version-15.0` | page as edited 2023-09-28 | 14.0 -> 15.0 table rebuilt from the guide on 2026-12-03 |

When you update a table, mark rows that are not in the OCA guide as `(not in guide)` and rows
not confirmed in any source as `(verify)`, and update the row here with the revision you
checked.

## OCA conventions (`odoo-task-core/references/oca-conventions.md`)

- `https://github.com/OCA/maintainer-tools/wiki` (conventions, "Install pre-commit", "Merge
  commits in pull requests")
- `https://github.com/OCA/maintainer-tools/wiki/Merge-commits-in-pull-requests`: source of the
  "Squash rules" section (own fix-ups, bot commits, Weblate commits per translator and
  language, reordering caveat). Checked 2026-12-03, page as edited 2023-10-21.
- `https://odoo-community.org/page/contributing`

## Test review checklist (`odoo-test-review/references/test-checklist.md`)

Distilled from OCA maintainer reviews of 19.0 pull requests; the evidence per rule, the
collection method and how to refresh it are in `docs/odoo-test-review-sources.md`.

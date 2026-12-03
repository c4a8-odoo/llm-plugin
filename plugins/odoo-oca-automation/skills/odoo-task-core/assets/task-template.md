# {{title}}

| field | value |
|---|---|
| status | open |
| module | {{module}} |
| fix on | {{source_version}} (and every later branch the module is on) |
| repo | {{repo}} ({{github}}) |
| found in | {{migration_pr_url}} (migration to {{version}}, head {{head_sha}}) |
| found | {{date}} by {{task}} |
| severity | {{severity}} |
| commit tag / bump | {{tag}} / {{bump}} |
| fix PR | none |

## Problem

What is wrong, the consequence for a user, and the Odoo mechanism behind it, in a few lines.

## Where

- `{{source_version}}`: `<path>:<line>` on `<upstream>/{{source_version}}` (commit `<sha>`)
- `{{version}}` migration PR: `<path>:<line>` at the PR head, if the code is still there
- Already fixed in the migration PR: commit `<sha>` (only when the migrator included the fix)

## Suggested fix

The fix in a few lines, with a code sketch when short, and the test that should prove it.

## Run

```
odoo-module-improvement mode=draft version={{source_version}} repo={{repo}} module={{module}} task="<one line>" task_file=<path of this file> related_pr={{github}}#{{pr}}
```

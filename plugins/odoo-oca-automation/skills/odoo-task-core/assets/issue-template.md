<!--
Body of a tracker issue (odoo-task-core section 2b). Write the issue in this shape; the task block
is what the orchestrator runs once a human moves the issue to the AI Queue. Humans edit the block
to change what runs (skill, arguments, mode); `status: proposed` means no human approved it yet.
The `version=` in args (the version the change lands on) decides which runner picks the issue:
only the orchestrator started for that Odoo version; without it, only a triage runner.
-->
{{One or two sentences: what should happen and why, for someone who reads nothing else.}}

<!-- odoo-automation:task -->
```text
skill: {{odoo-module-improvement}}
args: {{mode=draft version=18.0 repo=partner-contact github=OCA/partner-contact module=partner_firstname task="keep lastname on company conversion" related_pr=OCA/partner-contact#1234}}
status: proposed
```
<!-- /odoo-automation:task -->

## Problem

What is wrong, the consequence for a user, and the Odoo mechanism behind it, in a few lines.

## Where

- `{{source_version}}`: `<path>:<line>` on `<remote>/{{source_version}}` (commit `<sha>`)
- `{{version}}` migration PR: `<path>:<line>` at the PR head, if the code is still there
- Already fixed in the migration PR: commit `<sha>` (only when the migrator included the fix)

## Suggested fix

The fix in a few lines, with a code sketch when short, and the test that should prove it.

## Origin

| field | value |
|---|---|
| found in | {{PR URL}} (migration to {{version}}, head {{head_sha}}) |
| found | {{date}} by {{task}} |
| severity | {{blocker / should / nit}} |
| commit tag / bump | {{tag}} / {{bump}} |

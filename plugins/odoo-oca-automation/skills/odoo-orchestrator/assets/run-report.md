<!-- odoo-automation:run -->
**AI run {{n}}** · `{{skill}}` · mode `{{mode}}` · {{status}} · {{yyyy-mm-dd HH:MM}}

{{One to three sentences: what was done and what it means for the issue.}}

**Result**
- {{Branch `19.0-fix-...` on owner/repo, draft PR <url>, pending review on <url>, plan: see below, ...}}

**Questions** (answer in a comment, then move the issue to AI Queue)
1. {{Only questions the run could not decide; drop the section when there are none.}}

**Proposed next step:** `{{skill}} {{args}}` (written into the task block, `status: proposed`)
{{or: "none: move to Done if you agree".}}
{{When the next step waits for the PR reviewers: "Publish the PR if needed, then move this issue
to Waiting: it returns to AI Queue when a person responds on <PR links>."}}

<details><summary>Run details</summary>

- Task log: `{{log path}}` (local)
- Security review: {{counts per severity}}; issues: {{#a, #b (private tracker only)}}
- {{plan text when the run was in plan mode, or other details a reviewer needs}}

</details>

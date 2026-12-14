<!-- odoo-automation:run -->
**AI run {{n}}** · `{{skill}}` · mode `{{mode}}` · {{status}} · {{yyyy-mm-dd HH:MM}}

{{One to three sentences: what was done and what it means for the issue.}}

**Result**
- {{Branch `19.0-fix-...` on owner/repo, draft PR <url>, pending review on <url>, plan: see below, ...}}
- {{Pushed to a PR with our own pending review: "Pending review: 3 comments resolved and
  deleted, 1 left (`models/x.py:42`: needs a decision on ...)", or "... review deleted" when
  nothing was left; drop the line otherwise.}}

**Self-review** {{implementation runs that produced a PR only; drop the section otherwise}}
{{One line per fix round, when there were any: "Round 1: 2 blockers fixed in abc1234, def5678";
the last line says why the loop ended when blockers remain (cap of 2 rounds reached, no
progress, fix run blocked, needs a decision).}}
{{Merged TL;DR part 1 of the last PR, code and test review of the PR head: verdict, blockers,
open questions. Fix list: one line per remaining blocker/should finding, `file:line`, what to
change.}}

**Questions** (answer in a comment, then move the issue to AI Queue)
1. {{Only questions the run could not decide; drop the section when there are none.}}

**Proposed next step:** `{{skill}} {{args}}` (written into the task block, `status: proposed`)
{{or: "none: move to Done if you agree".}}
{{When the next step waits for the PR reviewers: "Publish the PR if needed, then move this issue
to Waiting: it returns to Human Review when a person asks for action on <PR links> (not on
approvals or bot messages) or the PRs are merged or closed; then queue the proposed step."}}

<details><summary>Run details</summary>

- Task log: `{{log path}}` (local)
- Security review: {{counts per severity}}; issues: {{#a, #b (private tracker only)}}
- Self-review plans: {{paths of the PR, code and test review plan files of every round (local)}}
- Fix rounds: {{task log path of each fix run (local)}}
- Pending review before the run: {{path of `<stamp>_pending-review.json` (local), the record of the deleted comments}}
- {{plan text when the run was in plan mode, or other details a reviewer needs}}

</details>

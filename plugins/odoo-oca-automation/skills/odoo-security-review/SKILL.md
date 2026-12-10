---
name: odoo-security-review
description: Local-only security analysis of an Odoo/OCA module (access rights, record rules, sudo, SQL injection, controllers, QWeb/XSS, file handling, secrets, external calls). Runs automatically as the LAST step of every odoo-* task (PR review, code review, migration, porting, improvement; a combined PR + code review on one head gets a single security review) and whenever the user asks for a security review, audit, vulnerability check or hardening of an Odoo module or PR. Writes the report next to the task log, records medium-or-higher findings under security/<odoo_version>/<repo>/<module>/ and, when the configured tracker repository is private or internal, files each of them as a tracker issue labelled security. Never posts to PRs, public repositories or upstream issues.
---

# Odoo security review

Follow `odoo-task-core` for arguments and log locations. This skill produces two things and
nothing else: a report file next to the task log, and one finding file per medium-or-higher
issue in the security folder, and, only when the configured tracker repository is private or
internal, one labelled tracker issue per such finding (step 7). Nothing else leaves the machine.
Maintainers decide what to disclose and how; an automation publishing an exploit path to a
public PR would do real harm, so even in `full` mode this skill never comments on PRs, pushes,
or opens issues anywhere but in that private tracker.

## When it runs

- At the end of every odoo-* task, on the module as it exists after that task (the PR head for
  a PR or code review, the working tree for a migration/port/improvement). The parent task passes
  `version`, `repo`, `module`, `pr`, `workdir` and, when available, the diff of what the parent
  task changed or reviewed. When `odoo-pr-review`, `odoo-code-review` and `odoo-test-review` (any
  two or all three) run back to back on the
  same PR head, run once, after the last of them; the other logs point at the same report.
  The orchestrator's self-review of a PR an implementation task just produced (task-core
  `references/pr-review-frame.md` 9.8) runs none: the task's own report covers that head.
- Standalone, when a user asks for it. Then check the required inputs (`version`, `repo`, `module`;
  task-core section 4) and create your own task log (`task=security-review`) before doing the review.

## Procedure

1. **Inventory** the module. List models, controllers, wizards, reports, data/demo, security
   files, static JS, manifest keys. Note the Odoo version: what counts as safe differs
   (`attrs` exists in 16, not 17; `<tree>` in 17, not 19).
2. **Baseline vs delta.** Read `references/checklist.md` and work through every category over
   the whole module, but mark each finding as `introduced by this change`, `pre-existing` or
   `unclear`. The parent task needs the distinction: pre-existing issues inform maintainers,
   introduced ones can block a `full` submission.
3. **Grep first, then read.** Each checklist category lists grep patterns; run them over the
   module to find candidates quickly (`git grep -n` in the module folder), then read the
   surrounding code to confirm or discard. A pattern hit is not a finding; a confirmed path from
   an attacker-controlled input to an unwanted effect is.
4. **Classify** each confirmed finding with `references/severity.md`. Be honest about
   exploitability: internal-user-only issues behind proper ACLs are rarely above medium; anything
   reachable with `auth="public"` or by portal users starts at medium.
5. **Write the report** from `assets/report-template.md` to
   `logs/<version>/<repo>/<module>/<pr>/<yyyy-mm-dd>_<HHMM>_security-review.md` (same folder as
   the parent task log). Include everything down to info level; keep each finding to a few lines
   plus location.
6. **Record findings** at or above `security_min_severity` with the helper, one call per finding,
   using the body format in `assets/finding-body-template.md`:

   ```bash
   AUTOMATION finding --version 19.0 --repo partner-contact --module partner_contact_access_link --pr pr-1234 --severity high --title "Public controller returns contacts of any company" --location "controllers/main.py:57" --cwe CWE-639 --body-file finding.md --min-severity medium
   ```

   Pass the caller's `security_min_severity` as `--min-severity` and, when given,
   `--security-root <security_root>` before the command.

   The helper appends to `security/<version>/<repo>/<module>/index.md`. Before recording,
   read that index: if the same issue is already listed and still `open`, do not add a duplicate;
   mention in the report that it is already tracked and, if the status changed (fixed by this PR),
   edit the status cell of the existing row and finding file to `fixed <date> <pr>`.
7. **Track findings in a private tracker.** When the project configuration has a `tracker`
   (odoo-task-core section 2b) and its repository is **private or internal**, every finding
   recorded in step 6 also becomes a tracker issue in **New**, labelled with
   `tracker.security_label` (default `security`). The body is the finding file's content plus a
   task block a human can approve to fix it, and a `## Origin` table (version, repo, module, PR,
   severity, introduced or pre-existing, local finding file):

   ```text
   skill: odoo-module-improvement
   args: mode=draft version=<version> repo=<repo> github=<github> module=<module> task="harden: <title>"
   status: proposed
   ```

   ```bash
   AUTOMATION tracker-create --security --origin security-review --severity <severity> [--pr <pr url>] --title "[security][<severity>] <module>: <title>" --body-file issue.md --key security/<repo>/<module>/<version>/<slug of the title>
   ```

   The issue is labelled `security`, `severity:<severity>`, `origin:security-review` and, from
   the task block, `version:<version>`, `task:module-improvement` and `repo:<repo>`
   (odoo-task-core section 2b, "Labelling issues"). When the task has a PR (the reviewed PR, or
   the PR the task opened), always pass it as `--pr`: the issue links the existing PR in its
   text and as `related_pr` of the task block. `--security` adds the label and refuses (exit 4,
   nothing created) when the tracker is public: then the finding stays local only, and the
   report says so. `created: false` means the finding is already tracked: with `--pr` the helper
   has commented the new PR on it once (`pr_linked`); comment otherwise only when something
   changed (fixed by this PR). Add the issue URL to the report next to the finding. A
   finding below `security_min_severity` gets no issue. The fix PR the human may later queue is
   an ordinary public PR: its body and commits use the safe public wording of "What to say to
   the maintainers", never the issue's details.
8. **Report back** to the parent task: counts per severity, the report file name, the tracker
   issues created or updated (step 7), and the list of `introduced` findings at or above `block_full_on_severity`. The parent writes only the counts
   and file name into its task log.

## What to say to the maintainers

The parent task (code review, PR body) may mention a finding publicly only in a form that helps
fixing without handing out a recipe: "missing record rule on `project.timeline.config`, any
internal user can read all rows" is fine; a request URL that dumps data is not. Never link or
name the security tracker issue, the finding file or the report in public text. Critical findings
in released code are reported privately to the OCA security contact
(security@odoo-community.org) by a human; write that recommendation in the report, do not send it.

## Reference material

- `references/checklist.md`: categories, grep patterns, what makes each one a real finding.
- `references/severity.md`: rubric with Odoo examples per level.
- `assets/report-template.md`, `assets/finding-body-template.md`.

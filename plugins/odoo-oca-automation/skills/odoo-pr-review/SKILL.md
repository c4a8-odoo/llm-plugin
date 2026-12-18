---
name: odoo-pr-review
description: Review the structure of a pull request in an OCA/Odoo repository - OCA commit messages and PR title, one logical change per commit and PR, manifest changes (version left to the bot, depends, external_dependencies, installable), the build pipeline (pre-commit, test jobs, runboat, codecov - which job fails and why) and coding style that pre-commit does not enforce (headers, naming, file layout, README fragments, i18n, test hygiene). Produces a review plan (plan mode), a pending GitHub review (draft mode) or a submitted review (full mode). Use when asked to check a PR's commits, manifest, CI, style or OCA conventions; a plain "review this PR" runs this skill first and then odoo-code-review. Does not judge whether the change works (that is odoo-code-review). Follows odoo-task-core and ends with odoo-security-review.
---

# Odoo PR review (structure)

Follow `odoo-task-core` first: arguments, mode, required inputs, task log, and section 9 (the shared
frame for pull request reviews: gathering, TL;DR, delivery per mode, combined runs, closing
security review). This skill adds what a structural OCA review looks at.

Required arguments: `version`, `repo`, `pr`. `module` limits the review to those modules;
without it, every module the PR touches is reviewed. Task name for the log: `pr-review`.
For a `[MIG]` PR the source version is read from the PR's commit history
(`odoo-task-core/references/pr-review-frame.md` 9.7 step 1), not passed as an argument.

## 1. What this skill judges, and what it leaves alone

In scope: everything a maintainer checks before reading the code for meaning.

- Commit messages, PR title and body, commit granularity and order.
- Manifest and metadata changes.
- The build pipeline: which CI job is red, why, and whether the PR caused it.
- Coding style and module layout beyond what pre-commit enforces, test hygiene, documentation
  fragments, translations files.

Out of scope: whether the change is correct, complete, tested for the right behaviour, or the
right approach for the module and the OCA ecosystem. That is `odoo-code-review`. When you notice
such a problem while reading, do not comment on it: in a combined run leave it to the code
review; standalone, write it under **Follow-ups** as `odoo-code-review pr=<n>` with one line
saying what to look at.

## 2. Review

Work through `references/pr-checklist.md` and stop collecting when you have what matters; a
review with four precise comments beats one with forty.

1. **Blockers**: wrong base branch; unrelated changes in one PR; a `[MIG]` PR that also improves
   (new behaviour goes to a separate PR; a bug fix included in a `[MIG]` PR is not a finding but
   a source-version task, task-core 9.7 step 2); squashed history in a
   `[MIG]`; `external_dependencies` missing for a new import; CI red because the module's tests
   fail; `[MIG]` manifest version not `X.0.1.0.0` or `installable` false.
2. **Commits**: `[TAG] module: imperative summary`, tag matches the content, body says why, no
   `fixup`/`wip`/merge commits, ports and migrations carry the source commits unchanged (as
   oca-port applies them: original author, date and message). One logical change per commit;
   for `[MIG]` the sequence history -> pre-commit commit -> `[MIG]` commit. Commits that OCA
   rules say should be squashed are found with section 2c and listed explicitly in the review
   summary, one line per commit; the review never squashes them itself.
3. **AI attribution, on every commit the PR adds**: an AI contributor is credited with
   `Assisted-by:`, never with `Co-Authored-By:`. Scan the full message of every commit written
   for this PR, not only the ones the diff makes interesting (section 2a). Commits copied
   unchanged by oca-port from the source branch are skipped: they are already merged
   upstream and must stay as they are. Each `Co-Authored-By:` line naming
   an AI assistant is a **blocker**; the fix is to amend the commit and replace the line with
   `Assisted-by: <assistant>`. A `Co-Authored-By:` line for a human co-author is fine.
4. **Manifest and metadata**: `odoo-task-core/references/oca-conventions.md`. A missing version
   bump is **not** a finding: the OCA bot bumps at merge time (`ocabot merge patch|minor|major|nobump`).
   In a repository without the merge bot, the repository's own habit decides
   (`oca-conventions.md`, "Repositories without the merge bot").
   State the bump size you recommend in the review summary; ask for a manual bump to be dropped
   unless migration scripts need the new folder name. Check `depends`, `external_dependencies`,
   `installable`, `development_status`, `maintainers`, `assets`.
5. **Build pipeline**: `gh pr checks`. For every red or missing job say which job, the cause in
   one line, and whether the PR caused it (compare with the latest run on the base branch;
   `gh run view <id> --log-failed` for the log). pre-commit red: one comment asking to run
   `pre-commit run -a`, never a list of the individual hook complaints. Runboat missing or
   failed to build: say so and why (usually a dependency not on the branch), unless the only
   cause is a temporary dependency on an unmerged PR, which is never mentioned
   (with `runboat_check: false` in the project configuration, odoo-task-core 2a, a missing
   runboat build is not mentioned at all)
   (`odoo-task-core/references/pr-review-frame.md` 9.2). Codecov drop: nit,
   and only when the PR adds untested code.
6. **Coding style beyond pre-commit**: license header, file and XML id naming, one model per
   file, `_()` on user-facing strings, `_logger` not `print`, `tests/` layout and test hygiene
   (`TransactionCase`, `setUpClass`, `tracking_disable`, tags, no `cr.commit`, no sleep), views
   using the syntax of the target version, assets declared in the manifest. Never comment on
   what pre-commit will fix or already enforces; check that CI is green instead. When
   `odoo-test-review` runs in the same session, leave the test-hygiene items to it.
7. **Documentation and generated files**: `readme/` fragments updated when behaviour or setup
   changes, `CONTRIBUTORS.rst` for non-trivial changes, generated `README.rst` /
   `index.html` consistent with the fragments, `i18n/` untouched (the bot regenerates).
8. **`[MIG]` against the OCA migration guide**: apply the process rules of the target
   version's wiki page (section 2b): PR title, commit sequence, manifest version, removed
   `migrations/` scripts and `CREDITS.rst` lines of past migrations, and the "Tasks NOT to do"
   (copyright years and original authors left unchanged). The page's technical "Tasks to do"
   (API replacements) belong to `odoo-code-review`; in a standalone run list any you notice
   under **Follow-ups**.

9. **`[MIG]`: source-version issues stay out of the review.** Process findings (commits, PR
   title, manifest, items 1 to 3 and 8) always concern the migration. A style, layout,
   documentation or test-hygiene finding that the module already has the same way on
   the source version (from the PR's history, 9.7 step 1; for example a missing license
   header, a test without tags, an outdated
   README fragment) is not commented on: sort it with
   `odoo-task-core/references/pr-review-frame.md` 9.7 and track it as a tracker issue in New (9.7 step 4),
   or, when the PR's discussion already raises it, defer it until the merge (frame 9.9).

Each finding that stays in the review becomes one inline comment with a severity prefix
(`blocker:`, `should:`, `nit:`),
the consequence, and the fix, as a ```suggestion block when a one-liner does it. Commit message
findings have no line in the diff: one comment in the review body for all of them, quoting the
expected message. Write for the author, who is usually a volunteer.

For `[MIG]`, a rule from the wiki page is quoted by its wording on the page and linked to it
(`.../Migration-to-version-<version>`), so the author can see it is the OCA rule and not the
reviewer's preference.

### 2a. Commit trailer scan

Read every commit message in full (`messageHeadline` + `messageBody`) for all commits of the
PR, then drop the ones oca-port copied from the source branch. A commit is such a copy when a
commit with the same author, author date and subject exists on `<SOURCE>/<source branch>`
(for a `[MIG]` PR the source version read from its history, pr-review-frame 9.7 step 1)
(`git log <SOURCE>/<source> --format='%an|%aI|%s' -- <module>`; compare dates as instants,
since GitHub reports UTC and `%aI` keeps the author's offset); in a `[MIG]` PR that is
the history before the pre-commit commit, in a port PR the source commits before the
adaptation commits. Everything else (pre-commit, `[MIG]`, adaptation, fix-up and any
non-port commit) is scanned:

```bash
gh pr view <pr> --repo <owner>/<repo> --json commits \
  --jq '.commits[] | "=== \(.oid[0:10]) | \(.authors[0].name) | \(.authoredDate) | \(.messageHeadline)\n\(.messageBody)"' > commits.txt
grep -inE '^co-authored-by:.*(claude|anthropic|copilot|chatgpt|openai|gpt|codex|gemini|bard|jules|cursor|devin|aider|codeium|windsurf|amazon q|codewhisperer|tabnine|sourcegraph|cody|mistral|llama|\[bot\]|\bai\b|assistant|llm)' commits.txt
```

The pattern is a net, not a judge: read each `Co-Authored-By:` line the PR contains and decide
whether it names a person or an AI tool (an unknown name with a `noreply` address of a tool
vendor, a `[bot]` account, or a model name is an AI). For every hit write one entry in the
review body (commits have no diff line): the short SHA, the offending line, and the expected
`Assisted-by: <same name and address>`. Record the scan result (number of commits read, hits)
in the log even when it is clean.

### 2b. OCA migration guide for the target version

For a `[MIG]` PR, read the OCA wiki page of the target branch once per run:
`https://github.com/OCA/maintainer-tools/wiki/Migration-to-version-<version>`, where
`<version>` is the PR's base branch (`19.0` -> `.../Migration-to-version-19.0`). When the
module skips versions (source branch older than `<version>` minus one), also read the page of
each intermediate version. Note the page's last-edited date in the log's **Context**. If the
page cannot be fetched, fall back to `odoo-module-migration/references/migration-process.md`
and `version-changes.md`, and say so in the log. The wiki page wins over this plugin's
references when they disagree.

### 2c. Commits to squash (report only)

Apply the squash rules of `odoo-task-core/references/oca-conventions.md` ("Squash rules"),
taken from the OCA wiki page "Merge commits in pull requests", to every commit of the PR, using
the same `commits.txt` as 2a plus the author of each commit (Weblate commits are only merged
per translator and language). Source-history contributor commits copied by oca-port (2a) are
never candidates; bot and Weblate commits are, wherever they sit. Also report several commits
of one logical change split without reason (same files, same intent, none standing on its
own). A `[FIX]` commit in a `[MIG]` PR that really fixes a bug is not a squash candidate and not a
finding: it becomes a source-version task (task-core 9.7 step 2). An `[IMP]` commit that really
improves is not a squash candidate but a blocker of its own (item 1: it belongs in a separate PR).

**Never squash, rebase or force-push yourself**, in any mode, and do not offer to: the review
only reports. List every candidate **explicitly** in the summary, one line each with short SHA,
subject and target, never as "please squash your fixup commits":

- **review body** (TL;DR part 2, the suggested review response), as its own block after the
  verdict line; this list is exempt from the six-line limit:

  ```
  should: please squash these commits:
  - `a1b2c3d4e5` "fix review" -> into `9f8e7d6c5b` "[MIG] partner_firstname: Migration to 19.0"
  - `0a1b2c3d4e` "Merge branch '19.0' into 19.0-mig-partner_firstname" -> drop, rebase on 19.0
  nit: bot and translation commits that can be merged:
  - `1c2d3e4f5a` "[UPD] README.rst" -> into `7b8c9d0e1f` "[IMP] partner_firstname: order option"
  - `2d3e4f5a6b` "Translated using Weblate (Italian)" -> merge with `3e4f5a6b7c` (same translator, Italian)
  ```

- **TL;DR part 1**: one line under "Needs attention", `Commits to squash: <n>` followed by the
  short SHAs;
- **task log**: the same list under **Outcome**, with the number of commits read, also when
  there is nothing to squash ("commits read: 12, to squash: 0").

Severity per the conventions: `should` for own intermediate commits, merge commits and extra
`[MIG]` commits; `nit` for bot and Weblate commits. A PR with only `nit` candidates is not
"needs changes" for this reason. In a combined run the list goes into the merged review body
with the other structural findings.

## 3. TL;DR specifics

Follow the TL;DR format from `odoo-task-core` section 9. Part 1 opens with `**Structure:**`
(ready / needs changes / blocked), one sentence on the shape of the PR (class, number of
commits, what moves), the recommended merge bump, then only what needs attention. Part 2 is the
review body to post: verdict with the inline comments counted by severity, the findings without
a diff line (commit messages, PR title, CI, the squash list), bump size, model line. Inline
findings are not repeated there; no opening thanks and no list of what is fine (task-core 9.3).

```markdown
## TL;DR

**Structure:** needs changes. One `[FIX]` commit on `project_task_default_stage`.
Merge bump: patch.
Needs attention: test job fails in `test_project_task_default_stage` (introduced by the PR);
manifest version bumped by hand; commit title tagged `[IMP]` for a bug fix.

**Suggested review response:**
> Needs changes before a functional review. Inline comments: 1 should.
> blocker: the test job is red (`test_default_stage_on_create`), see the checks tab.
> should: please retag the commit `[FIX] project_task_default_stage: ...`, it fixes #123.
> Suggested merge: `ocabot merge patch`.
> Reviewed with Claude Opus 5.5 (thinking: high).
```

The manifest bump is an inline comment on the `version` line, so the body only counts it.

## 4. Deliver

Per mode exactly as `odoo-task-core` section 9 describes. In a combined run (this skill
followed by `odoo-code-review` on the same PR) store your comments as
`<stamp>_pr-review-comments.json` in the log folder and leave the GitHub review to the code
review; standalone, create or submit the review yourself. In a gated combined run (the
orchestrator's review chain: the code review, and the test review after it, follow only when
the structure is ok) apply the
gate of `odoo-task-core` `references/pr-review-frame.md` 9.5: no blocker, store and hand on
(`code review: continue`); a blocker, deliver yourself (`code review: skipped, structural
blockers`).

When `odoo-test-review` follows as well, the code review does not post either; the test
review posts the one review (`pr-review-frame.md` 9.5, "With the test review"). Your part is
the same: store and hand on.

In a self-review of the automation's own PR (`pr-review-frame.md` 9.8) there is no gate and no
hand-over: `plan` mode, write your plan, no `code review: ...` line, no security review, and
TL;DR part 2 is the fix list. Pending CI checks are not a finding there.

**Follow-ups** suggests `odoo-code-review` when it did not run in the same session, and
`odoo-module-improvement` for work the automation could do (for example "pre-commit repair" or
"regenerate README").

## 5. Hand-off to the security review

Per `odoo-task-core` section 9 (frame 9.6). In a combined run the security review runs once,
in the skill that posts, before it delivers; your log's **Security review** section then names
that report. When you post yourself (standalone, or the gate stopped on structural blockers),
run it before you deliver and add the findings the PR introduced as comments of your review
(no issue); pre-existing findings become `security` issues unless already tracked (for a
`[MIG]` PR on the source version), not review comments.

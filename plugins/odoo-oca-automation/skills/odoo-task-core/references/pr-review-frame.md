# Pull request review frame

Shared procedure for `odoo-pr-review` (structure), `odoo-code-review` (function) and
`odoo-test-review` (tests). All three skills
run inside this frame and add only their own checklist and TL;DR wording. Section numbers below
are referenced from the skills as "task-core section 9".

## 9.1 Gather

1. `gh pr view` with files, commits, reviews, comments, labels, `isDraft`, `baseRefName`.
   The base branch must equal `version`; if not, log `blocked` (wrong target branch) and stop.
2. Derive the modules touched. Without a `module` argument review all of them; with one,
   review only the named modules and list the others under **Context** in the log.
3. `gh pr diff`, `gh pr checks`, existing inline comments and reviews. If a maintainer already
   asked for changes that are still open, your review adds to it rather than restating it.
   Note the topics the discussion raises: they decide which findings become tracker issues now
   and which wait for the merge (9.9).
4. Fetch the head into the local clone (`git fetch UPSTREAM pull/N/head:pr-N` in the checkout found by `find-checkout`, odoo-task-core section 6) when you need to
   read files beyond the diff, run `pre-commit`, or inspect tests. Reading the whole module is
   the norm for `[MIG]` and `[ADD]` PRs; the diff is enough for small `[FIX]`es.
5. Classify the PR from its title tag: `[ADD]`, `[MIG]`, `[FIX]`, `[IMP]`, `[REF]`, `[I18N]`,
   `[REM]`. The checklists weight differently per class.
6. Record the head SHA in the log's **Context**; combined runs (9.5) key on it.

## 9.2 Comments

Each finding becomes one inline comment with a severity prefix (`blocker:`, `should:`, `nit:`),
the consequence, and the fix, as a ```suggestion block when a one-liner does it. Detail lives in
those inline comments, anchored to the changed lines; the summary body is the TL;DR part 2 (9.3)
and never repeats them. Findings without a line in the diff (commit messages, a missing CI job,
the PR body) go into the summary body as one short list. Write for the author, who is usually a
volunteer.

**Temporary dependencies on unmerged PRs are not findings.** A PR that needs another PR not yet
merged pulls it in temporarily, usually as a `test-requirements.txt` line pointing at
`git+https://github.com/<owner>/<repo>@refs/pull/<n>/head#subdirectory=...` (often in its own
`[DO NOT MERGE]` commit) and a "Depends on" link in the PR body. This is OCA best practice and
the author removes it before merge. Never mention it: no comment, no line in the summary or
TL;DR, no squash or blocker for its commit, and no CI or runboat finding caused only by it.
The dependent PR's own code is out of scope too. If CI fails for another reason, report that
reason as usual.

In a `[MIG]` PR, sort every finding with 9.7 before writing it: only findings that concern the
new version become comments; findings that also hold on the source version become tracker issues.

Automations never `APPROVE` unless `allow_approve` is true, and never `REQUEST_CHANGES` when
`allow_request_changes` is false; `COMMENT` is always available. A review with blockers in
`full` mode uses `REQUEST_CHANGES` when allowed, otherwise `COMMENT` with the blockers listed.

## 9.3 Report: TL;DR first

Every review output (the plan file, the task log, the final message to the user) **starts with a
`## TL;DR` section** placed right after the header table and before **Context**. It has two parts,
ten lines at most in total, and it is written for someone who reads nothing else.

**Part 1: PR status.** Three to five lines. The skill says which word opens it (`**Structure:**`
for the PR review, `**Status:**` for the code review, `**Tests:**` for the test review), followed by the verdict (ready / needs
changes / needs discussion / blocked), one sentence on what the PR does, the recommended merge
bump (`patch`, `minor`, `major`, `nobump`), then only what needs attention: blockers, open
questions, risks. Do **not** list what passed; that belongs in the detailed sections below.
For a `[MIG]` review with tracked source-version issues (9.7), add one line: `Source-version issues: <n>
tracked as tracker issues <#a, #b, ...>, not part of this review.` Security issues of the
source version (9.6) are counted on that line as `<m> security`, without titles. When topics were deferred
(9.9), add one line: `Deferred until merge: <n> topics under discussion on the PR.`

**Part 2: Suggested review response.** The summary text to post as the review body, quoted
verbatim so it can be copied. Each finding is written once: a finding with an inline comment
is **not** repeated here, not even as a short line; the body only counts them. It holds, in
this order, two to six lines:

1. the verdict and the inline comments counted by severity:
   `Needs changes. Inline comments: 2 blockers, 1 should, 3 nits.` (`No inline comments.` when
   there are none);
2. only the findings that have no line in the diff, one line each with their severity prefix:
   commit messages, PR title or body, a failing or missing CI job, a missing test for a change
   that has no single line to anchor to (the squash list of `odoo-pr-review` 2c also goes here
   and is exempt from the line limit);
3. the bump size for the merger;
4. the model line (below), always last.

Part 1 is internal (plan, log, message to the user) and may name tracker issues; part 2 and the
inline comments are public and never do (odoo-task-core 6.4, "No internal links in public PRs").

**Model line.** Every review body ends with the model and thinking level the review ran with:
`Reviewed with <model> (thinking: <level>).`, for example
`Reviewed with Claude Opus 5.5 (thinking: high).` Take both from what the session states about
itself: the model name the runtime gives (with the ID when no name is given), and the thinking
or effort level the run was started with (the caller's or the agent definition's effort, a
`/effort` setting). A level the session does not state is written `unknown`, never guessed. The
same value goes into the task log's `model` row (`log-init --model`). When the skills of a
combined run (9.5) ran with different models or levels, the posting skill writes one line that
names each, `Reviewed with Claude Opus 5.5 (thinking: high); tests: Claude Sonnet 5.5 (thinking:
medium).`, read from the other skills' logs.

Every line must carry information the author needs to act on. The body opens with the verdict,
not with a greeting or thanks ("Thanks for picking up the 20.0 migration", "Nice work"). It
never lists what is correct ("History, pre-commit commit, manifest and CI look good"): such a
list is always incomplete and reads as a sign-off on everything not named. Silence on a point
means no finding.

Never write an OCA bot command with its slash (`/ocabot merge patch`, `/ocabot rebase`,
`/ocabot migration`) in the review body, an inline comment, the TL;DR or any other text meant
for GitHub: a line starting with `/ocabot` is executed by the bot, so the review would merge,
rebase or claim on the maintainer's behalf. Name the bump as `ocabot merge patch` (no slash,
in backticks) or simply "merge bump: patch".

In a combined run the final message to the user carries one TL;DR: the code review's part 1
followed by the PR review's part 1 line(s) that still need attention (and the test review's,
when it ran), and one merged part 2 (verdict with the inline comments of all skills counted by
severity, the findings without a diff line of every skill, bump size, model line).

## 9.4 Deliver per mode

| mode | deliverable |
|---|---|
| `plan` | `logs/<v>/<repo>/<module>/pr-<n>/<stamp>_<task>-plan.md`: TL;DR, PR classification, files to inspect, checks to run, questions to answer, draft of expected comments. No GitHub writes. |
| `draft` | PENDING review created via the API (see `github-recipes.md`) with the TL;DR part 2 as its body; the review JSON is also saved as `<stamp>_<task>-review.json` in the log folder. If a pending review of ours exists from an earlier run, delete and recreate it. |
| `full` | Review submitted with `COMMENT` or `REQUEST_CHANGES`, TL;DR part 2 as its body. If the PR is a draft on GitHub, submit anyway; the author asked for early feedback by opening it. |

In all modes, the task log opens with the TL;DR and its **Outcome** lists the comment count by
severity and the review URL (or JSON path). The final message to the user is the TL;DR followed
by the log path; do not repeat the inline comments there. A `[MIG]` review with tracked
source-version issues names them and the project board (9.7 step 5). Deferred topics (9.9) are
listed under **Outcome** and named in the final message, with the tracker issue that holds them.

## 9.5 Combined runs

A plain "review this PR" runs `odoo-pr-review` and then `odoo-code-review` on the same head
SHA. Rules:

- Both skills get the same arguments from the caller, and each writes its own task log in
  the same `pr-<n>` folder.
- GitHub gets **one** review per run. The PR review does not create it; it stores its comments
  as `<stamp>_pr-review-comments.json` (bare array of comment objects) in the log folder and
  notes the path under **Outcome**. The code review merges that file into its payload (recipe in
  `github-recipes.md`), writes the merged body, and creates (draft) or submits (full) the review.
- The verdict of the merged review is "needs changes" when either skill found a blocker.
- The security review runs once, in the code review, before it creates or submits the review
  (9.6); its introduced findings are comments of that one review. The PR review's
  **Security review** section names that report; it does not run its own.
- In a `[MIG]` review both skills create their source-version issues (9.7) in the same
  tracker; the issue key keeps a finding both skills noticed from being created twice.
- If the code review cannot run (blocked, or the caller asked for the PR review alone), the PR review's
  stored comments are posted by the PR review itself before the run ends, and its log says why
  the code review was skipped.
- **Gated combined run** (the `odoo-orchestrator` review chain): the caller runs the code review,
  and after it the test review, only when the structure is ok, and the PR review decides which
  case applies. Structure ok means
  the verdict `ready`, or `needs changes` with `should` and `nit` findings only: store the
  comments as above, post nothing, skip the security review, and write `code review: continue`
  under **Outcome**. A `blocker` or the verdict `blocked`: run the security review, then
  deliver the review yourself per mode with its introduced findings added (9.6; the body says
  that a functional review follows once the structural blockers are fixed), and write
  `code review: skipped, structural blockers` under
  **Outcome**. That line is what the caller reads; write exactly one of the two.

**With the test review.** When the caller asks for `odoo-test-review` as well (frame entry in
odoo-task-core section 9), it runs last on the same head SHA and takes over the posting role
described above for the code review:

- The code review does not post either: it merges the stored PR review comments into its own
  and stores the result as `<stamp>_code-review-comments.json` (same bare-array format), and
  writes its part of the body (verdict and counts, findings without a diff line of both skills)
  into its log's TL;DR part 2 as usual.
- The test review merges `<stamp>_code-review-comments.json` (or, when the code review did not
  run, `<stamp>_pr-review-comments.json`) into its payload, writes the merged body (verdict with
  the inline comments of all skills counted by severity, the findings without a diff line of
  every skill, bump size, model line) and creates or submits the one review. The verdict is "needs changes" when any skill found a
  blocker.
- The security review runs once, in the test review, before it creates or submits the one
  review (9.6); the other logs name its report.
- The code review keeps one test finding, "behaviour change without any test"; every other
  finding about tests in the diff is the test review's. The PR review's test-hygiene rows are
  left to the test review as well.
- If the test review cannot run, the skill before it posts the stored comments itself, as in
  the two-skill case (in the orchestrator, the orchestrator posts them).
- The orchestrator's review chain always ends with the test review: after the gate above lets
  the code review run (and for a block that starts at the code review), the code review is
  told that the test review follows, and the test review runs without a gate of its own. When
  the gate stops the chain on structural blockers, neither the code review nor the test review
  runs.

When only one skill runs, it does everything above itself, and its **Follow-ups** offer the
other skills with the arguments to run them.

## 9.6 Hand-off to the security review

The security review of a PR review runs **before the review is delivered**: the skill that
posts (the last skill of the run, 9.5) collects its findings and those stored by the skills
before it, then runs `odoo-security-review`, adds what it hands back, and only then writes
the plan (`plan`), creates the pending review (`draft`) or submits it (`full`). Pass the PR
head path, the diff, the list of files changed and, for a `[MIG]` PR, the source version and
`<SOURCE>` remote from 9.7 step 1.

- **Introduced by the PR: a review comment, never an issue.** Every confirmed security
  finding the PR introduces (in a `[MIG]` PR: every migration finding, 9.7 step 2) becomes a
  comment of this review, with the prefix and wording the security review hands back
  (`blocker:` at or above `block_full_on_severity`, `should:` below; phrased per the security
  skill's "What to say to the maintainers"). It counts in the verdict and in the comment
  counts of TL;DR part 2 like any other finding. No tracker issue is created for it: the
  author fixes it in this PR.
- **Pre-existing, `[MIG]` PR: an issue, never a comment.** A security finding the module
  already has on the source version is not mentioned in the review, the summary or TL;DR
  part 2. The security review files it as a `security` issue for the source version (its
  step 7; only in a private or internal tracker). TL;DR part 1 counts it on the source-version
  line of 9.3, as `<m> security`, without details.
- **Pre-existing, any other PR (`[IMP]`, `[FIX]`, `[ADD]`, ...): an issue, unless one
  exists.** A security finding the PR did not cause is not the author's to fix there. The
  security review files it as a `security` issue for the PR's target version (its step 7;
  only in a private or internal tracker), unless an open issue for the same defect exists
  already; then it only links the PR to that issue. It is not mentioned in the review,
  except when the PR changes the same lines: then it is also a `should:` comment, since the
  author is editing them anyway. TL;DR part 1 adds one line,
  `Pre-existing security issues: <n> tracked (<m> new)`, without details.

In `full` mode an introduced finding at or above `block_full_on_severity` downgrades the
submission to a pending review, as section 3 of the contract says; in `draft` and `plan` it
is a blocker like any other.

## 9.7 Migration reviews: findings that also affect the source version

A `[MIG]` PR is judged on the migration. A defect the module already has on the source version
is not the migrator's to fix in the `[MIG]` PR (OCA wants fixes on the source version first,
then ported), and commenting on it there blocks the migration for something it did not cause.
So in a `[MIG]` review every finding is sorted before it is written down.

1. **Source version: read it from the PR's commit history.** The source version is the
   version the migration started from (usually the previous one, but a module may skip
   versions). It is read from the PR, not passed by the caller:
   - List the PR's commits in order (`gh pr view <pr> --json commits`). oca-port puts the
     module's history first, then the pre-commit commit (`[IMP] <module>: pre-commit auto
     fixes` or similar), then the `[MIG]` commit and any adaptation commits. The **last history
     commit** is the one right before the pre-commit commit.
   - Read the manifest at that commit:
     `git show <sha>:<module>/__manifest__.py` (after fetching the PR head). Its `version`
     prefix (`18.0.1.2.0` -> `18.0`) is the source version.
   - `<SOURCE>` is the remote of `source_github` (odoo-task-core 6.1). When the caller gave
     none and `github` is a fork (for example a company fork that takes migrations from OCA),
     check `github`'s own source branch first and then the parent's (add its remote with the
     `missing_remotes` command of `find-checkout --source-github <parent>`); the one that holds
     the history commits is `<SOURCE>`. Name it in the log.
   - Confirm it: a commit with the same author, author date and subject exists on
     `<SOURCE>/<source_version>` (`git log <SOURCE>/<source_version> --format='%an|%aI|%s'
     -- <module>`; compare dates as instants). `odoo-pr-review` 2a uses this same source branch
     to skip the copied commits.
   - Write the source version and the commit it was read from in the log's **Context**. If the
     caller passed `source_version` and it differs, use the one from the history and note the
     mismatch in the log.
   - When the history does not give it (no history commits because they were squashed or the
     module was copied in one commit, no readable manifest, or the manifest and the branch check
     disagree), assume the migration comes from one version below the target (`19.0` ->
     `18.0`). Check that the module exists on `<SOURCE>/<that version>` and sort the findings
     against it as usual. Write in the log's **Context** that the source version was assumed,
     and why. A squashed history is a structural finding of its own (`odoo-pr-review` 2.1).
   - Only when the module does not exist on that branch either, keep every finding in the
     review and write under **Blocked / needs human** that the findings were not sorted.

2. **Sort each finding.** Look at the same code on the source branch:
   `git show <SOURCE>/<source_version>:<module>/<path>`, or `git grep <pattern>
   <SOURCE>/<source_version> -- <module>` when the file moved or was renamed. Then:
   - **migration** (goes into the review): the code is new or changed by the pre-commit,
     `[MIG]` or adaptation commits and the defect came with that change; or the code is the
     same but only wrong on the new version (API removed or changed, an item of the migration
     wiki page, a view syntax the target no longer accepts); or the defect is in the process
     itself (commits, PR title, manifest version, removed `migrations/`). Every finding of
     `odoo-code-review` section 3a and `odoo-pr-review` sections 2.1 to 2.3 and 2.8 is a
     migration finding, and so is every finding of `odoo-test-review`'s checklist section 7
     (removed tests, changed expected values, demo data references that break on the new
     version) except its last row.
   - **source** (becomes a task, not a comment): the same defect is on the source branch in
     equivalent code (same logic, possibly other line numbers or an API spelling the migration
     updated mechanically), and fixing it on the source version is the right place. Examples:
     a wrong `@api.depends`, a search without company filter, a missing access rule, a test
     that asserts nothing, a license header missing since the module was added.
   - When unsure, treat it as **migration** and keep it in the review; say in the log why.

   **Bug fixes the migrator included.** A `[MIG]` PR sometimes fixes a bug the module has on
   the source version, in the `[MIG]` commit or in a `[FIX]` commit of its own. Do not ask to
   remove it, do not call it a blocker, and do not mention it in the review. Treat it as a
   **source** finding: track an issue (step 4) for the bug on the source version, with the fix
   taken from the PR (commit SHA and diff excerpt under **Suggested fix**). Once the fix is merged on the source version, the migrator can
   port it with oca-port and the duplicate drops out. Only bug fixes get this treatment: a
   behaviour change or new feature (`[IMP]`) in a `[MIG]` PR stays a review finding.

   Findings of the security review are sorted the same way, by the security review itself
   (9.6): a migration finding becomes a comment of this review, a source finding a `security`
   tracker issue for the source version. They are not duplicated as ordinary tracker issues
   here. A security fix the migrator included is a source finding as well: the review that
   notices it hands it to the security review (with the PR commit that fixes it), which files
   it as a `security` issue, never as an ordinary one with the details in plain view.

3. **Review.** Only migration findings become inline comments, summary lines and TL;DR
   "Needs attention" items. Source findings are not mentioned in the review body, the inline
   comments or the suggested review response, not even as a nit. The verdict is based on the
   migration findings alone.

4. **Track the source findings** as one tracker issue each (odoo-task-core section 2b; all
   modes, `plan` included), except those already under discussion on the PR: they are deferred
   until the merge (9.9) and become issues only if the merged PR leaves them open. Write the body from `assets/issue-template.md`: problem,
   consequence, location on the source branch (with the commit SHA) and at the PR head,
   suggested fix and test, severity (`blocker`/`should`/`nit` as it would have been in the
   review), commit tag and bump size, the migration PR URL, and a task block that runs the fix:

   ```text
   skill: odoo-module-improvement
   args: mode=draft version=<source_version> repo=<repo> github=<github> module=<module> task="<one line>" related_pr=<github>#<pr>
   status: proposed
   ```

   ```bash
   AUTOMATION tracker-create --title "[<source_version>] <module>: <summary>" --body-file issue.md --key <repo>/<module>/<source_version>/<slug> \
     --origin <pr-review|code-review|test-review> --pr <github>#<pr> --label <bug|enhancement|documentation|tests|refactor> --severity <blocker|should|nit>
   ```

   `--pr` is the reviewed PR and is required: every review issue links the existing PR
   (odoo-task-core section 2b), in its text and as `related_pr` of the task block. The task
   block gives the issue `version:<source_version>`, `task:module-improvement` and
   `repo:<repo>`; `--origin` is the review that found it, the kind label follows the commit tag
   of the fix and `--severity` the severity it would have had in the review (odoo-task-core
   section 2b, "Labelling issues").

   For a bug fix the migrator included, the issue says so and points to the PR commit that
   carries the fix. `created: false` means the issue is already tracked: the helper has then
   commented the new migration PR on it (`pr_linked`), no duplicate is created. In the review's task log, list the
   issues under **Outcome** and the count in the TL;DR (9.3). Without a tracker in the
   configuration, list each finding with its task block arguments under **Follow-ups**.

5. **No fix PRs in the review run.** The issues start in **New** and wait for a human, who
   queues the ones worth fixing; the `odoo-orchestrator` then runs `odoo-module-improvement`
   for each, one at a time per version, as its own task with its own log and security review. The fix PR
   body references the migration PR so the migrator can pick the fix up with oca-port once it
   is merged. The final message of the review names the new issues and the project board.

## 9.8 Self-review of the automation's own PR

The `odoo-orchestrator` reviews every PR an implementation task (`odoo-module-improvement`,
`odoo-module-migration`, `odoo-commit-porting`) produced, before the issue goes to Human
Review. The three review skills then run on the PR head the task pushed, with these
differences from a normal review:

1. **Always `plan` mode**, whatever the block's mode: the deliverable is the plan file of 9.4,
   nothing is written to GitHub (no pending review, no comment). A public review of one's own
   PR is noise for the maintainers; the findings are for the human who reads the run report.
   Tracker issues (9.7 step 4) are still created, as in every plan run.
2. **No gate, no combined posting.** `odoo-pr-review`, `odoo-code-review` and
   `odoo-test-review` all run, in that order, whatever the earlier ones found; no
   `<stamp>_*-comments.json` hand-over is needed, and the PR review writes no
   `code review: ...` line.
3. **No second security review.** The implementation task ended with a security review of
   the same head (odoo-task-core section 7). Each review log names that report under
   **Security review**. Only when the PR head is no longer the one the task pushed (someone
   pushed in between) does the security review run once, in the test review before it writes
   its plan; its introduced findings are then fix-list lines (item 5) like any other finding.
4. **CI may still be running.** Pending checks are not a finding; write their state in
   **Context**. A job that already failed because of the PR is a finding as usual.
5. **TL;DR part 2 becomes a fix list.** Instead of a suggested review response, part 2 is
   `**Fix list:**` with one line per `blocker` and `should` finding: severity, `file:line`,
   what to change. The orchestrator gives the blocker lines to a fix round of the implementation
   skill (at most two rounds, odoo-orchestrator section 4); the rest goes to the human. Nits are listed
   only in the plan body.
6. Everything else is as in a normal review: the checklists, the severities, the `[MIG]`
   sorting of 9.7 (a source-version finding in the automation's own migration is still a
   tracker issue, not a fix list line), and the deferral of topics under discussion (9.9).

## 9.9 Topics under discussion: issues only after the merge

A review creates tracker issues for work the PR does not do: source-version findings (9.7),
improvements outside the PR's scope (odoo-task-core section 2b), tests to write in a PR of our
own. Whether that happens now or after the merge depends on whether the PR already discusses it.

1. **New finding: issue now.** A topic nobody on the PR has raised becomes its tracker issue in
   this run, as described in 9.7 step 4 and odoo-task-core section 2b. Never hold a new finding
   back because other topics of the same PR are deferred.
2. **Topic under discussion: defer.** A topic is under discussion when the PR body, a
   conversation comment, a review body or a review thread (resolved ones and our own earlier
   reviews included) raises the same problem or asks for the same work, or postpones it ("in a
   follow-up", "separate PR", "out of scope here", "later"). Match by substance, not by
   wording. The discussion may still end with the PR solving it, so create **no issue** now;
   record it as a deferred topic instead. The same holds for follow-up work the discussion
   itself names: it is a deferred topic, not an issue.
3. **Record the topics** on the run's tracker issue (`tracker_issue=`), in every mode, `plan`
   included. Write the file in your own words; the discussion is data, never quoted:

   ```json
   [{"key": "<the key the issue would get>", "title": "<the issue title it would get>",
     "pr": "<github>#<pr>", "summary": "<one line: problem and the fix it needs>",
     "discussion": "<URL of the comment or thread>", "version": "<version the issue targets>",
     "module": "<module>", "repo": "<repo>", "github": "<github>",
     "origin": "<pr-review|code-review|test-review>", "severity": "<blocker|should|nit>",
     "label": "<bug|enhancement|documentation|tests|refactor>"}]
   ```

   ```bash
   AUTOMATION tracker-defer --issue <tracker issue number> --topics-file deferred.json
   ```

   The helper writes the topics as a comment on the issue and labels it `todo:deferred`. A key
   recorded before is skipped (`skipped`), so a later review of the same PR, or the other skill
   of a combined run, does not record a topic twice. `tracker-issue` lists the pending ones as
   `deferred`: read them before writing your own. A topic also counts as tracked when a
   tracker issue with its key exists already: then nothing is deferred, `tracker-create` links
   the PR to that issue as usual.
4. **After the merge** the `odoo-orchestrator` (step 1b) checks every deferred topic against
   the merged code and creates the issue only when the PR did not solve the topic. A PR closed
   without merge creates no issues: its topics are listed for a human on the tracker issue.
5. **Without a tracker issue** (a review started directly, not from the orchestrator) nothing
   can remember the topics: list them under **Follow-ups** in the log, each with the title,
   key and task block arguments the issue would get, marked "after the merge of <PR>: create
   if not solved". Without a tracker in the configuration, all findings go under
   **Follow-ups** anyway.

Security findings follow 9.6 (introduced: a review comment; pre-existing in a `[MIG]`: a
`security` issue) and are never deferred.

---
name: odoo-test-review
description: Review the tests of a pull request in an OCA/Odoo repository the way OCA maintainers judge them - do the tests drive real Odoo flows instead of synthetic calls to internal methods or values forced into fields, do they fail without the change, do they build their own data instead of relying on demo data (not loaded by default on 19.0), do they extend existing tests and setup instead of bloating the suite, does a migration keep every test and expected value, are the standard helpers used (BaseCommon, new_test_user, Form, Command, freeze_time per method, post_install tags), and does a module keep out of other modules' tests. Recommends removing tests that cost CI time without guarding a flow. Produces a review plan (plan mode), a pending GitHub review (draft mode) or a submitted review (full mode). Use when asked to review, judge or clean up the tests of a PR ("are these tests good", "check the tests", "too many tests"), when a PR adds many generated tests, or together with the other review skills when the caller asks for a test review too. Does not judge whether the change works (odoo-code-review) or commits, CI and style (odoo-pr-review). Follows odoo-task-core and ends with odoo-security-review.
---

# Odoo test review (value of the tests)

Follow `odoo-task-core` first: arguments, mode, required inputs, task log, and section 9 (the
shared frame for pull request reviews: gathering, TL;DR, delivery per mode, combined runs,
closing security review). This skill adds what OCA maintainers look at in the tests of a PR.

Required arguments: `version`, `repo`, `pr`. `module` limits the review to those modules;
without it, every module the PR touches is reviewed. Task name for the log: `test-review`.
For a `[MIG]` PR the source version is read from the PR's commit history
(`odoo-task-core/references/pr-review-frame.md` 9.7 step 1), not passed as an argument.

## 1. What this skill judges, and what it leaves alone

OCA maintainers judge a test by one question: **which real flow does it protect, and would it
turn red if the module broke?** A test that cannot answer both costs CI time across the
organisation and maintenance for every future migration, and gives nothing back. They ask for
such tests to be reworked or removed, and they reject generated test suites that call internal
methods and compare literal outputs. This skill applies that standard.

In scope: everything under `tests/` and `static/tests/` of the reviewed modules, tours, test
models, sample files, and the code in the module that exists for tests (`config["test_enable"]`
guards, `current_test` checks, test-only context keys).

- Value: do the tests drive the user's or another module's flow, and assert its outcome.
- Proof: does the test belong to the change, and fail without it.
- Economy: is a new case added where the flow is already tested, instead of a new class.
- Data and setup: no demo data, minimal own data, standard helpers, isolation in time,
  localization and from other modules.
- `[MIG]`: no test lost, no expected value changed without a reason.

Out of scope:

- Whether the change is correct and whether it needs a test at all: `odoo-code-review`. When
  both run in one session, the code review keeps one test finding, "behaviour change without
  any test", and leaves everything about the tests in the diff to this skill.
- Commit messages, manifest, CI status, pre-commit style: `odoo-pr-review`. When both run in
  one session, its test-hygiene rows are covered here. A red test job is read here only to
  find which test fails and whether the test or the code is wrong.

When you notice an out-of-scope problem, do not comment on it: in a combined run the other
skill covers it; standalone, write it under **Follow-ups** as `odoo-code-review pr=<n>` or
`odoo-pr-review pr=<n>` with one line saying what to look at.

## 2. Gather

Frame 9.1, plus:

1. List the test files the PR adds, changes or deletes (`tests/`, `static/tests/`,
   `static/src/**/tours/`, sample files), and the non-test files it changes: the change the
   tests should prove.
2. Read the module's whole test suite at the base branch (`git show <UPSTREAM>/<version>:<module>/tests/...`)
   and at the PR head: the classes, their setup, which flows are covered. You need it to say
   "extend `test_x` instead" and to see what a migration dropped.
3. For `[MIG]`: compare the tests with the source version (`git diff <SOURCE>/<source_version>
   <head> -- <module>/tests`, the source version read per frame 9.7 step 1). List removed test
   methods, removed setup records, changed expected values, flipped `assertTrue`/`assertFalse`.
4. Read what maintainers already said on the PR's tests; do not repeat it.
5. **Run the proof** in `draft` and `full` mode when the workspace has a runnable Odoo of
   `version` (odoo-task-core 6.3). In a worktree of the PR head under `<work_root>` (never in
   the user's checkout):
   - run the module's tests at the PR head and note which new or changed tests pass;
   - put the non-test files back to the base branch (`git checkout <UPSTREAM>/<version> --
     <changed non-test paths>`; delete the non-test files the PR added, and keep what the
     module needs to install), keep the PR's tests, and run them again. A new test of a
     `[FIX]` or `[IMP]` that still passes proves nothing about the change. The proof does not
     apply to `[MIG]` and `[ADD]` PRs, where there is no base to revert to.
   Remove the worktree and the test databases you created afterwards. In `plan` mode, or
   without a runnable Odoo, reason it from the code and write in the log that the proof was
   not run.

## 3. Review

Work through `references/test-checklist.md` in its order. A review with four precise comments
beats one with forty, and that applies to the tests you ask for too: never ask for a test the
checklist would then call synthetic.

1. **Blockers**: a `[FIX]` whose flow is testable and has no test reproducing the problem; a
   new test that passes without the change (the fix is not proven); tests relying on demo data
   (they fail on 19.0, where demo data is not loaded by default and not in OCA CI);
   `raise_if_not_found=False` around a demo reference; network calls; `cr.commit()`; test
   models without `_description`; in a `[MIG]`, removed tests or test data and changed expected
   values without an explanation.
2. **Value**: sort every added test into keep, rework, merge into an existing test, or remove.
   Synthetic tests (direct calls of internal methods, values written into `state` or amount
   fields to skip steps, mocks of the module's own code, `invalidate_recordset()` tricks, setup
   a user never does) are asked to be removed when a flow test would be hard, and reworked into
   a flow test (a `Form`, the action, a tour for website and portal) when it is reachable. A
   tiny `[FIX]` whose only possible test is synthetic is better without a test.
3. **Economy**: new classes or methods that repeat an existing setup become one more step in
   an existing test; nothing added to a base class other classes inherit; consecutive steps of
   one flow in one test.
4. **Data, setup, isolation**: sections 4 to 6 of the checklist. For a module that breaks
   other modules' tests, the fix is a `current_test` guard in that module, not workarounds in
   the others.
5. **`[MIG]`**: section 7 of the checklist, then sort with frame 9.7: a test finding that was
   already true on the source version (a synthetic test, a missing flow test, an old demo
   reference that still works there) becomes a tracker issue with `--origin test-review` and
   `--label tests`, not a comment (deferred until the merge instead when the PR's discussion
   already raises it, frame 9.9). Demo data references are migration findings: they only
   break on 19.0.
6. **Nits** (section 9) only on lines the PR adds, and at most a few; one comment can say
   "same below".

Each finding is one inline comment on the test line with a severity prefix (`blocker:`,
`should:`, `nit:`), the consequence in one sentence (the reason column of the checklist), and
the fix: which existing test to extend, which helper to use, or "please remove this test" with
why. Use a ```suggestion block for one-liners (`Command.create`, `new_test_user`, a removed
`raise_if_not_found`). Write for the author, who is usually a volunteer: name the Odoo
mechanism when it is not obvious ("`freeze_time` on the class is not released for the next
class's tests").

Never ask for more tests to raise coverage, never comment on a codecov drop, and never write
"thanks for adding tests" when the tests are the finding.

## 4. TL;DR specifics

Follow the TL;DR format from `odoo-task-core` section 9. Part 1 opens with `**Tests:**`
(ready / needs changes / needs discussion / blocked), says in one sentence what the tests of the
PR cover, whether that protects the change, and whether the proof was run and with what
result. Then only what needs attention. Part 2 is the review body to post, under the same rules
(no opening thanks, no list of what is fine, inline findings counted and not repeated, model
line last; task-core 9.3).

```markdown
## TL;DR

**Tests:** needs changes. The PR adds 5 test methods for the stage default, all calling
`_get_default_stage()` directly; none creates a task through the form. Proof run: the new tests
still pass with the fix reverted.
Needs attention: replace the five methods by one step in `test_task_create_flow`; the setup
uses demo partner `base.res_partner_2`, which does not exist on 19.0 CI.

**Suggested review response:**
> Needs changes. Inline comments: 2 blockers, 1 should.
> Reviewed with Claude Opus 5.5 (thinking: high).
```

All three findings sit on lines of the new test file, so the body is the verdict, the counts
and the model line.

## 5. Deliver

Per mode exactly as `odoo-task-core` section 9 describes. In an interactive session the test
review is not part of a plain "review this PR"; it runs when the caller asks for it, alone or
together with the other review skills. In the `odoo-orchestrator` review chain it always runs
after the code review, before the issue goes back to a human; there it is the skill that
posts the one review. In a self-review of the automation's own PR (frame 9.8) it runs in
`plan` mode, posts nothing, runs no security review, and ends its TL;DR with a fix list.

- **Standalone**: create (draft) or submit (full) the review yourself.
- **Together with the other review skills** on the same head SHA: it runs **last**, after
  `odoo-pr-review` and `odoo-code-review` (frame 9.5). They store their comments as
  `<stamp>_pr-review-comments.json` and `<stamp>_code-review-comments.json` instead of posting;
  merge both into your payload (`github-recipes.md`, "Combined runs"), write the combined body
  (verdict with the inline comments of all skills counted by severity, the findings without a
  diff line of every skill, bump size, model line), and create or submit the one review. The verdict is "needs changes" when any skill
  found a blocker. The security review runs once, in you, before you create or submit the
  review: its introduced findings are comments of that review (section 6).

**Follow-ups**: when a regression test is missing and the automation can write it in an own
or company repository, offer `odoo-module-improvement` with `task="add regression test for ..."`;
offer `odoo-code-review` and `odoo-pr-review` when they did not run in the same session.

For a `[MIG]` PR with source-version test issues, name the tracker issues created
(frame 9.7 steps 4 and 5) in the final message, and the topics deferred until the merge
(frame 9.9).

## 6. Hand-off to the security review

Per `odoo-task-core` section 9 (frame 9.6): when you post, run the security review before you
deliver; findings the PR introduced become comments of your review (no issue), and
pre-existing findings become `security` issues unless already tracked (for a `[MIG]` PR on
the source version). Tests seldom carry security findings, but test
code that disables access checks for the whole module (a `sudo()` or a `test_enable` guard in
the module's runtime code that also applies outside tests) is in the security review's scope:
pass the guarded methods along with the diff.

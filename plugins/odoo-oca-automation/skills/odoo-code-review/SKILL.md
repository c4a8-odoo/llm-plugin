---
name: odoo-code-review
description: Review the functional correctness of a pull request in an OCA/Odoo repository and whether the change fits the Odoo/OCA ecosystem - does it do what the PR claims, Odoo ORM/API correctness (compute/depends, create/write, search, sudo, SQL, translations, multi-company), access rights for new models, migration scripts when the data model changes, tests that prove the behaviour, APIs valid on the target version, the right module and extension point, no duplicate of an existing OCA module, no breakage for modules that depend on it. Produces a review plan (plan mode), a pending GitHub review (draft mode) or a submitted review (full mode). Use when asked whether a PR works, is correct, is the right approach or belongs in OCA; a plain "review this PR" runs odoo-pr-review first and then this skill. Does not comment on commit messages, manifest version, CI or style (that is odoo-pr-review). Follows odoo-task-core and ends with odoo-security-review.
---

# Odoo code review (functional correctness and ecosystem fit)

Follow `odoo-task-core` first: arguments, mode, required inputs, task log, and section 9 (the shared
frame for pull request reviews: gathering, TL;DR, delivery per mode, combined runs, closing
security review). This skill adds what a functional OCA review looks at.

Required arguments: `version`, `repo`, `pr`. `module` limits the review to those modules;
without it, every module the PR touches is reviewed. Task name for the log: `code-review`.
For a `[MIG]` PR the source version is read from the PR's commit history (section 3b), not
passed as an argument.

## 1. What this skill judges, and what it leaves alone

In scope: whether the change works and whether it belongs.

- Does the code do what the PR body and the linked issue say, for every case it touches,
  including the ones the author did not think of (empty recordsets, multi-record, multi-company,
  inactive records, the UI path and the API path).
- Odoo ORM and API correctness on the target version.
- Access rights and migration scripts that the change makes necessary.
- Tests that prove the behaviour, not just tests that exist.
- Ecosystem fit: right module, right extension point, no duplicate of existing OCA work, no
  silent behaviour change for existing users, no breakage for modules that inherit from or
  depend on this one.

Out of scope: commit messages, PR title, manifest version, CI status, formatting, naming,
file layout, README fragments. That is `odoo-pr-review`. When you notice such a problem, do not
comment on it: in a combined run it is already covered; standalone, write it under
**Follow-ups** as `odoo-pr-review pr=<n>` with one line saying what to look at. The one
exception is a CI test failure in the module under review: read it, because it usually points
at a functional problem, and comment on the cause, not on the red job.

The quality of the tests in the diff (synthetic tests, demo data, bloat, lost tests in a
migration, helpers, isolation) is `odoo-test-review`'s. When it runs in the same session, keep
only "behaviour change without any test" from section 3 step 5 and leave the rest to it;
standalone, check step 5 as written and offer `odoo-test-review pr=<n>` under **Follow-ups**
when the tests need a closer look.

## 2. Understand the intent before judging the code

1. Read the PR body, the linked issue and the discussion. Write the claim in one sentence in
   the log's **Context**: "makes X happen when Y". The review measures the diff against that.
2. Read `readme/DESCRIPTION.rst` and the module's models to know what the module promises.
3. Find who else depends on what the PR touches: grep the repo (and the well-known dependants
   listed in the module's README or `gh search code`) for `_inherit` of the models, calls of
   the renamed or changed methods, `inherit_id` of the changed views, `ref=` of the changed
   XML ids. A change that is right for this module and breaks three others is not right.
4. Fetch the head (`git fetch UPSTREAM pull/N/head:pr-N` in the checkout found by `find-checkout`, odoo-task-core section 6) and read the surrounding code, not only
   the diff; the bug is often in the lines the diff did not touch. Read the whole module for
   `[MIG]` and `[ADD]`.

## 3. Review

Work through `references/review-checklist.md` and stop collecting when you have what matters; a
review with four precise comments beats one with forty.

1. **Blockers**: the change does not do what it claims, or breaks a case it must handle; new
   model without `ir.model.access.csv` lines; field removed or renamed without a migration
   script; migration script that cannot run (wrong folder, wrong API, no `openupgradelib`
   guard); API that no longer exists on the target version; `sudo()` or raw SQL that changes
   what a user may see or do without a stated reason; behaviour change without a test; a
   method or field that other OCA modules use, renamed or removed without a shim.
2. **Correctness**: `odoo-task-core/references/odoo-orm-pitfalls.md`. Trace every compute and
   its `@api.depends`; every `create`/`write`/`unlink` override for `super()` and multi-record
   handling; every search for the missing `active`/company filter and the order with `limit=1`;
   onchange vs compute; `ensure_one()` where singleton semantics are assumed; translations
   evaluated at the right time; defaults from `self.env.company`, not the user's first company.
3. **Ecosystem fit**: is this the right module (or should it live in the module that owns the
   model, or in an existing OCA module that already does it: search the repo and
   `gh search repos --owner OCA`); does it use the extension point Odoo offers (`_inherit`,
   hooks, `_get_*` methods, view inheritance) instead of copying core code or monkey-patching;
   is it generic and configurable rather than one customer's rule; does it keep the current
   behaviour as the default for existing users (new behaviour opt-in via a setting or a field
   default); does it pull in Enterprise or a dependency the repo does not accept; if it works
   around a core bug, say that the fix belongs in `odoo/odoo` and the workaround should be
   marked as such.
4. **Class-specific**: for `[MIG]` apply the OCA migration guide of the target version
   (section 3a) and `odoo-module-migration/references/version-changes.md` for source..target,
   and check that behaviour is preserved, not just that it installs. For
   `[FIX]` check that the test fails without the fix and that the fix addresses the cause, not
   the symptom. For `[ADD]` check the data model (names, relations, required fields, company
   scoping) because it is hard to change after release. For `[IMP]` check backwards
   compatibility. For `[REF]` check that behaviour is unchanged and the tests still assert
   something.
5. **Tests**: do they exercise the changed path and assert the outcome, cover the constraint
   and permission paths, and would they fail if the change were reverted? A test that only
   calls the method is not a test of the behaviour. Test style and tags are `odoo-pr-review`'s;
   the deeper test checks are in `odoo-test-review/references/test-checklist.md` (section 1
   above says when to leave them to that skill). Do not ask for a test a tiny fix can only get
   as a synthetic method call.
6. **Functional sanity**: for UI changes, say that a manual check on runboat is still needed
   and what to click; for reports and wizards, check the demo data makes the path reachable.

### 3a. `[MIG]`: the OCA migration guide of the target version

Read `https://github.com/OCA/maintainer-tools/wiki/Migration-to-version-<version>`, where
`<version>` is the PR's base branch (for 19.0: `.../Migration-to-version-19.0`), once per
run. When the module skips versions, read the page of every intermediate version too; the page
itself asks for that. Note the page's last-edited date in the log's **Context**. If it cannot
be fetched, use `version-changes.md` alone and say so in the log. The wiki page wins over
`version-changes.md` when they disagree.

Go through every item of the page's **"Tasks to do in the migration"** list that concerns
code (API replacements, renamed fields and parameters, removed decorators, controller route
types, domain and `read_group` APIs, test setup changes such as demo data and
`FakeModelLoader`, view attributes). For each: grep the migrated module at the PR head for the
old form, and read the hits. An item still in its old form is a finding:

- **blocker** when the old form fails on the target (install error, removed import, removed
  field or parameter, test setup that no longer works) or silently changes behaviour (for
  example a precision name that no longer exists and falls back to a default);
- **should** when the old form still works but the page says to replace it;
- **nit** for the page's optional items ("consider ...", "optional").

The process items of the page (version, commits, `migrations/` removal, `CREDITS.rst`,
copyright years, authors) are `odoo-pr-review`'s; do not repeat them. Quote the page's rule in
the comment and link the page. Also check the opposite direction: a migration commit that
changes behaviour beyond what the page and the target API require is a `[MIG]` doing an `[IMP]`,
which belongs in a separate PR. A bug fix in the migration commit is different: do not ask to
remove it; track it as a source-version task and offer a fix PR on the source version
(`odoo-task-core/references/pr-review-frame.md` 9.7 step 2).

### 3b. `[MIG]`: what was already wrong on the source version

Reading the whole module of a `[MIG]` PR surfaces defects the module already had before the
migration. Sort every finding with `odoo-task-core/references/pr-review-frame.md` 9.7 before
writing it. The source version is the version the migration started from, read from the
manifest of the last oca-port history commit in the PR (9.7 step 1). A finding that exists the
same way on that version (wrong `@api.depends`,
missing company filter, missing access rule, a test that asserts nothing) is **not** commented
on in the migration PR. It becomes a tracker issue in New for a fix on the source version (pr-review-frame 9.7),
which a human queues for the orchestrator when it is worth fixing. A finding the PR's
discussion already raises gets no issue yet: it is deferred until the merge (frame 9.9).
The review keeps only what the migration introduced or what is wrong on the new version alone;
the items of 3a always belong there.

Each finding that stays in the review becomes one inline comment with a severity prefix
(`blocker:`, `should:`, `nit:`),
the consequence ("this recomputes for every line change", "this returns the first company's
value for a user in company B"), and the fix, as a ```suggestion block when a one-liner does
it. Write for the author, who is usually a volunteer: explain the Odoo mechanism behind the
finding in one sentence when it is not obvious.

## 4. TL;DR specifics

Follow the TL;DR format from `odoo-task-core` section 9. Part 1 opens with `**Status:**`
(ready to merge / needs changes / needs discussion / blocked), what the PR tries to improve in
one sentence, whether that is a good idea for the module and the OCA repo, and the recommended
merge bump. Then only what needs attention: blockers, open questions, risks, missing tests.
Do **not** list what passed. Part 2 is the review body to post, under the same rules (no
opening thanks, no list of what is fine, inline findings counted and not repeated, model line
last; task-core 9.3). For a `[MIG]` PR both parts
carry migration findings only; the source-version tasks get the single count line of task-core
9.3 in part 1 and are never in part 2.

```markdown
## TL;DR

**Status:** needs changes. Moves the stage default from the view to a compute on
`project.task`; sensible, it fixes the reported bug at the source and keeps the behaviour for
existing users. Merge bump: patch.
Needs attention: no regression test for the reported case; `sudo()` on line 42 is unjustified;
`project_task_stage_mgmt` overrides the same default and will now lose.

**Suggested review response:**
> Needs changes. Inline comments: 1 blocker, 1 should.
> blocker: no test reproduces #123; please add one before merge.
> Suggested merge: `ocabot merge patch`.
> Reviewed with Claude Opus 5.5 (thinking: high).
```

The `sudo()` blocker and the `project_task_stage_mgmt` remark are inline comments, so the body
only counts them; the missing test has no line in the diff, so it is written out.

## 5. Deliver

Per mode exactly as `odoo-task-core` section 9 describes. In a combined run (after
`odoo-pr-review` on the same PR) merge the stored `<stamp>_pr-review-comments.json` into your
review payload, run the security review and add its introduced findings (section 6), and
write the combined body: the verdict with the inline comments of both skills (security
comments included) counted by severity, the findings without a diff line of both, the bump
size, the model line. The verdict is "needs changes"
when either skill found a blocker. When `odoo-test-review` follows on the same head, do not
post: store the merged comments as `<stamp>_code-review-comments.json` and leave the review
and the security review to it (`odoo-task-core/references/pr-review-frame.md` 9.5, "With the
test review"). In a self-review of the automation's own PR (frame 9.8): `plan` mode, nothing
stored or posted, no security review, TL;DR part 2 is the fix list.

**Follow-ups** suggests `odoo-module-improvement` or porting tasks when the review found work
the automation could do (for example "tests missing": offer `task="add tests for ..."`), and
`odoo-pr-review` when it did not run in the same session.

For a `[MIG]` PR with source-version issues, name the tracker issues created
(`odoo-task-core/references/pr-review-frame.md` 9.7 steps 4 and 5) in the final message; fix PRs
are opened later, from the queue, after a human approved them.

Issues for work the PR does not do follow frame 9.9: a new finding becomes an issue right
away; a topic already under discussion on the PR is recorded as deferred and becomes an issue
only if the merged PR leaves it open.

## 6. Hand-off to the security review

Per `odoo-task-core/references/pr-review-frame.md` 9.6. When you are the skill that posts, run
the security review **before** you deliver, then:

- add every security finding the PR introduced as a comment of your review, with the prefix
  and safe wording the security review hands back (`blocker:` at or above
  `block_full_on_severity`, `should:` below), and count it in the verdict. No tracker issue
  for it;
- in a `[MIG]` PR, leave pre-existing findings out of the review: the security review files
  those the source version already has as `security` issues for the source version (count
  them in TL;DR part 1, 9.3);
- in any other PR (`[IMP]`, `[FIX]`, ...), leave pre-existing findings out too, unless the PR
  changes the same lines (then also a `should:` comment): the security review files each as
  a `security` issue for the target version, unless an open issue for it exists already
  (count them in TL;DR part 1, frame 9.6).

Pass the PR head path, the diff, the list of files changed and, for a `[MIG]` PR, the source
version and `<SOURCE>` remote of section 3b.

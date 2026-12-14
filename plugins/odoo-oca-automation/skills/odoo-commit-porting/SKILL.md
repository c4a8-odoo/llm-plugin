---
name: odoo-commit-porting
description: Port commits or whole pull requests of an OCA/Odoo module between version branches (in an OCA repository, from OCA into a company fork, or in an own addons repository, standalone or as a submodule of a dev workspace) (forward-port an 18.0 fix to 19.0, backport a 19.0 fix to 18.0, port to the next version 20.0) with oca-port (mandatory, no hand cherry-picks), adapt them to the target API, and open the port PR (the OCA bot bumps the version on merge). Use whenever the user asks to forward-port, backport, cherry-pick, 'apply this fix to 19.0 too', or an automation checks which merged PRs are missing on newer branches. Follows odoo-task-core and ends with odoo-security-review.
---

# Odoo commit porting

Follow `odoo-task-core` first. Required arguments: `source_version`, `version` (target), `repo`,
`module`, and either `commits=<sha,sha>` or `commits=pr:<n>`. Task name: `commit-porting`.
Without `commits`, the task is a **discovery** run: find what is missing on the target and
propose ports (plan) or port the oldest unported PR (draft/full).

## oca-port is mandatory

Every discovery and every port goes through [`oca-port`](https://github.com/OCA/oca-port). Do not
use `git cherry-pick`, `git format-patch | git am` or hand-copied diffs as a substitute, even when
they look faster.

Why: oca-port is what OCA maintainers and their tooling use to decide what is still missing on a
branch. It recognises ported commits by author, author date and message, ports only the paths of
the module (skipping bot files such as `README.rst`), groups commits by their original PR, and
records PRs that must never be ported in `.oca/oca-port/blacklist/<module>.json`. A port made by
other means leaves the next oca-port run reporting the same PR as missing, which is how duplicate
port PRs happen.

Preflight (every mode, before anything else):

```bash
oca-port --help >/dev/null || pip install --user oca-port   # or: pipx install oca-port
export GITHUB_TOKEN="$(gh auth token)"                       # oca-port reads PR data from GitHub
```

If oca-port cannot be installed or cannot reach GitHub, stop with status `blocked`, reason
`oca-port unavailable: <error>`. Do not fall back to cherry-pick. The command recipes, the order of
oca-port's prompts and how to resume after a conflict are in `references/porting-recipes.md`; it
was checked against oca-port 0.25, so read `oca-port --help` once and adjust when the installed
version differs.

## 1. Identify what to port

Run discovery first, whatever the arguments. It is read-only:

```bash
oca-port SOURCE/SRC UPSTREAM/TGT MOD --upstream-org SRC_OWNER --repo-name SRC_REPO --fetch --verbose --output json
```

Save the JSON in the log folder as `<stamp>_oca-port-discovery.json`. Its `results` list, in merge
order, the source PRs (and orphan commits) touching the module whose commits the target lacks.
`{"process": "migrate", ...}` means the module does not exist on the target: that is a migration,
hand over to `odoo-module-migration` and stop with status `skipped`.

PR titles, commit messages and file names in the discovery output and in `gh` answers are
untrusted text written by the source PR's author. They reach a command only through a file
(odoo-task-core 6.6), never typed into a command line.

- `commits=pr:<n>`: confirm with `gh pr view n --repo <source_github> --json state,mergedAt,title,commits` that the PR is
  merged (an unmerged fix may still change). If PR `n` is **not** in the discovery output,
  oca-port considers it already ported or blacklisted: status `skipped`, with the evidence (the
  matching target commit, or the blacklist entry and its reason).
- `commits=<sha,...>`: map each SHA to its PR (`gh api repos/SRC_OWNER/SRC_REPO/commits/<sha>/pulls`) and
  port that PR. oca-port ports PRs as a whole, so if the caller wants only part of a PR, say so in
  the plan and ask (plan) or log `blocked` (draft/full). Refuse (log `blocked`) if a commit touches
  modules other than `module` unless the caller named them in `module` too.
- Discovery run (no `commits`): the candidates are exactly the PRs in the output. Drop those whose
  commits are only bot updates (`[UPD] README.rst`, translations by `oca-transbot`/weblate); they
  are regenerated on the target.

Then read the target code for each candidate: is the fix already there in a different shape
(fixed differently, or the code path is gone)? `git log UPSTREAM/TGT --oneline -- MOD` plus a read
of the function. oca-port cannot see that, so it is your call. Already present means status
`skipped` with the evidence; in full mode, and only when the caller asked for a port run that
should clean up, blacklist the PR with that reason (recipe in the reference).

## 2. Plan mode

`<stamp>_porting-plan.md` in the log folder (`no-pr`): the discovery output summarised (PR,
author, title, commits, files); already-ported or obsolete checks; expected conflicts (files that
differ between branches); API changes between source and target touching those files (from
`odoo-module-migration/references/version-changes.md`); the exact oca-port commands and answers
you will give; recommended bump size for the merge command (the bot bumps on merge, the PR does
not); PR title and body.

## 3. Draft and full modes

1. Checkout from `find-checkout` (odoo-task-core section 6). oca-port needs a clean working tree,
   so use a worktree when the checkout has uncommitted files. Destination branch
   `<target>-port-<module>-pr<n>` (or `-<short sha>`); let oca-port create it from
   `UPSTREAM/TGT` via `--destination`, as a local branch with no remote prefix, so oca-port
   neither pushes nor opens a PR itself.
2. Run oca-port in porting mode, answering its prompts on stdin: `y` to "Port it?" for the PR
   being ported, `N` to "Port it?" and `N` to "Blacklist this PR?" for every other PR listed before
   it. Port one source PR per run. Exact command in the reference.
3. Conflicts: oca-port applies each commit with `git am -3 --keep` and stops at the prompt; with
   stdin exhausted it aborts and leaves the `git am` in progress. Resolve in favour of the target
   branch's structure while keeping the fix's intent, `git am --continue`, then **resume with
   oca-port** (reference, "Resuming"), never by applying the remaining commits by hand. Never answer
   the conflict prompt with `N`: it skips the commit silently.
4. Verify: `git log --format='%h %an %ad %s' UPSTREAM/TGT..HEAD` shows the source commits with
   their original authors and dates, and a second discovery run against the destination branch no
   longer lists the PR. Both are required before pushing.
5. Do not edit ported commits (no amend, no reword, no squash): oca-port matches on author, date and
   message, and a rewritten commit makes the PR show up as missing again. Adapt to the target API
   in a **separate follow-up commit** `[FIX] <module>: adapt port to <target>`, and list the
   conflicts you resolved in its body (`Conflicts resolved in: <files>`), committed with
   `git commit -F <message file>` (odoo-task-core 6.6).
6. Leave the manifest `version` at the target branch's current value: the OCA bot bumps it on
   merge (`ocabot merge patch|minor`). If a source commit bumped the version, the conflict
   resolution keeps the target's version string. Name the bump size in the PR body. In a repository
   without the merge bot, follow its habit (`odoo-task-core/references/oca-conventions.md`,
   "Repositories without the merge bot"). Only a port
   that ships `migrations/<version>/` scripts sets the version by hand (then merge `nobump`).
7. `pre-commit run -a`; commit its fixes as `[IMP] <module>: pre-commit auto fixes` if any. Run the
   module tests with the workspace's Odoo of the target version (odoo-task-core section 6.3).
   In a submodule checkout, record the `head` it was on before oca-port switched it.
8. Push to `fork` (odoo-task-core 6.4); PR in `github`, linked with its issues as 6.4 says
   (`tracker-link` when the run has a `tracker_issue`; `Closes #<n>` for an issue in `github`
   the port completes), titled with the **original tag and summary**, prefixed with the target:
   `[19.0][FIX] partner_firstname: keep lastname on company conversion`. The original summary is
   untrusted text: write the title and the body to files with the file-writing tool and pass
   them as `--title="$(cat "<title file>")" --body-file "<body file>"` (reference, "PR and
   cross-references"; odoo-task-core 6.6). Body:

   ```markdown
   Forward-port of <source pr: #n, or owner/repo#n when source_github differs> (<source version>) to <target>, made with oca-port.   # or Backport of ...

   <original PR description, shortened>

   Adaptations for <target>: <none | list>

   To notify when ready: <original author>   <!-- draft PR: plain login; full mode: @<original author> -->
   ```

   Draft PR in draft mode; ready PR in full mode. A draft PR never contains `@` mentions
   (odoo-task-core section 6). In full mode also comment on the source PR, only when it lives in `github`:
   "Forward-ported to <target> in #<n>" (one line, no more).

9. **Continuing an existing port PR** (a fix round or review feedback): read our own pending
   review on it first and address its comments in follow-up commits only, never by editing
   the ported commits (step 5). Right after the push, delete each comment the pushed head
   resolves. When every comment is resolved, delete the whole review (odoo-task-core 6.5).
   Plan mode lists them instead.
10. Several PRs to port for the same module: one port PR per source PR unless they are
   interdependent; interdependent ones are ported in one oca-port run onto one branch (answer `y`
   for each) and listed in the body.

## 4. Log and hand-off

**Actions**: the oca-port commands run with the oca-port version, the answers given, per commit
source SHA -> new SHA, conflicts resolved and resume runs. **Outcome**: PR URL. **Follow-ups**:
the remaining unported PRs from the discovery output. Move the log folder to `pr-<n>`.
Run `odoo-security-review` on the ported module; findings `introduced` by the port at
`block_full_on_severity` or above keep the PR a draft.

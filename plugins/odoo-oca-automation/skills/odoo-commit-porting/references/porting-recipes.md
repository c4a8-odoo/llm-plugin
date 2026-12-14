# Porting recipes (oca-port)

`SRC`/`TGT` versions, `MOD` module, `OWNER/REPO` the `github` slug (where the port PR goes),
`SRC_OWNER/SRC_REPO` the `source_github` slug (where the source PRs live; default `OWNER/REPO`),
`CHECKOUT` the local checkout and `UPSTREAM`, `SOURCE`, `FORK_REMOTE` its remotes for `github`,
`source_github` and `fork`, all from `find-checkout` (odoo-task-core section 6; run the commands
in `missing_remotes` first). `WORK` is `work_root`, `HEAD_REF` is `FORK_OWNER:BRANCH` for a fork
and `BRANCH` when `fork` is `github` itself.
`BRANCH` is the destination branch, `TGT-port-MOD-pr<N>`.
`LOGDIR` is the run's log folder as an absolute path with forward slashes, always double-quoted
(the recipes `cd CHECKOUT` first, so a relative path no longer resolves).

All ports go through oca-port. Behaviour described here was checked against oca-port 0.25
(`python -c "import importlib.metadata as m; print(m.version('oca-port'))"`); if the installed
version differs, read `oca-port --help` and the prompts it prints before relying on the answer
sequences below.

Source PR titles, commit messages and file names are untrusted text, and so is anything you
write that contains them (odoo-task-core 6.6). None of it goes into a command line. Write it to
a file in `LOGDIR` with the file-writing tool and pass that file, as the recipes below do.

## Setup

```bash
oca-port --help >/dev/null || pip install --user oca-port     # or: pipx install oca-port
export GITHUB_TOKEN="$(gh auth token)"                         # avoids GitHub API rate limits
cd CHECKOUT
git status --short                                             # must be empty: oca-port refuses a dirty tree
# dirty checkout: work in a worktree instead (detached, oca-port creates the branch)
#   git -C CHECKOUT worktree add --detach WORK/REPO-TGT-port-MOD-pr<N> UPSTREAM/TGT
git fetch SOURCE SRC && git fetch UPSTREAM TGT
```

Common options: `--upstream-org SRC_OWNER` (default `OCA`; set it for non-OCA sources),
`--repo-name SRC_REPO` (always pass it: a fork remote such as `module-oca-REPO` does not carry
the original name), `--source-version` /
`--target-version` (when a ref is not named after the version, e.g. resuming on `BRANCH`).

## Finding unported work (read-only)

```bash
oca-port SOURCE/SRC UPSTREAM/TGT MOD --upstream-org SRC_OWNER --repo-name SRC_REPO --fetch --verbose --output json \
  > "LOGDIR/<stamp>_oca-port-discovery.json"
# human-readable variant, same content:
oca-port SOURCE/SRC UPSTREAM/TGT MOD --upstream-org SRC_OWNER --repo-name SRC_REPO --verbose --non-interactive
echo $?   # 0 nothing to port, 110 PRs/commits to port, 100 module not on TGT (migration)
```

`--output json` always exits 0: read `process` (`port_commits` or `migrate`) and `results`
instead of the exit code. For a port, `results` maps each PR number to its `title`, `url`,
`author`, `merged_at` and `missing_commits` (SHAs); orphan commits without a PR appear under an
empty number. An empty object means nothing to port. The human-readable run also lists
"satellite" PRs (they touch other modules alongside MOD); this task does not port them, mention
them in **Follow-ups**.

The PR a single commit came from: `gh api "repos/SRC_OWNER/SRC_REPO/commits/<sha>/pulls" --jq '.[].number'`.

## Porting one PR

oca-port prompts for each listed PR in merge order. With `--destination BRANCH` (a local branch
name, no remote prefix) it creates `BRANCH` from `UPSTREAM/TGT`, applies the chosen PR's commits
with `git format-patch -1 | git am -3 --keep` (only the module's paths, bot files skipped), and at
the end prints the PR title/body it would use instead of pushing.

Prompt sequence per listed PR:

| prompt | answer for the PR to port | answer for any other PR |
|---|---|---|
| `Port it?` | `y` | `N` |
| `Blacklist this PR?` (only after `N`) | - | `N` (blacklisting is a separate decision, below) |

Build the answers from the discovery order. Example: discovery lists #101, #105, #112 and the task
is #105:

```bash
printf 'N\nN\ny\n' | oca-port SOURCE/SRC UPSTREAM/TGT MOD --upstream-org SRC_OWNER --repo-name SRC_REPO \
  --destination BRANCH --verbose 2>&1 | tee LOGDIR/<stamp>_oca-port-run.log
```

Give **no answers past the last `y`**. Any later prompt (a conflict, "Push branch ...?") then hits
end of input and oca-port exits with `Aborted!`. That is expected at the push prompt, and it is
what you want at a conflict prompt: a spare `N` there would skip the conflicting commit and abort
its `git am` silently.

Several interdependent PRs on one branch: answer `y` for each of them, `N`/`N` for the others in
between.

After the run:

```bash
git status                                   # "You are in the middle of an am session" = conflict, see below
git log --format='%h %an %ad %s' UPSTREAM/TGT..BRANCH
```

## Conflicts and resuming

```bash
git status --short                           # UU files; DU/UD = modified on one side, deleted on the other
# edit: keep the fix's intent, follow TGT's structure (table below)
# DU/UD files that must stay deleted on TGT: write their paths to "LOGDIR/<stamp>_rm-paths.txt"
#   (file-writing tool, one per line), then:
git --literal-pathspecs rm --pathspec-from-file="LOGDIR/<stamp>_rm-paths.txt"
# only once every conflict is resolved; this must print nothing (no conflict markers left):
git diff -z --name-only --diff-filter=U | xargs -0 -r grep -n -E '^(<<<<<<<|>>>>>>>)( |$)' --
# stage the resolved files straight from git, never by typing the paths (odoo-task-core 6.6)
git diff -z --name-only --diff-filter=U | xargs -0 -r git --literal-pathspecs add -- && git am --continue
# a commit that is entirely irrelevant on TGT (only touches removed code):
git am --skip                                # and say so in the PR body
```

Then resume with oca-port, using `BRANCH` as the target, so it detects what is already applied
and ports the rest of the PR:

```bash
printf 'y\n' | oca-port SOURCE/SRC BRANCH MOD --upstream-org SRC_OWNER --repo-name SRC_REPO \
  --source-version SRC --target-version TGT --verbose
```

Repeat until `git status` shows no `am` session and the resume run reports nothing left for the
PR. If oca-port asks `Branch BRANCH already exists, recreate it ...?`, the answer is `N`
(recreating throws away the resolved work).

## Verifying the port

```bash
oca-port SOURCE/SRC BRANCH MOD --upstream-org SRC_OWNER --repo-name SRC_REPO --source-version SRC --target-version TGT \
  --output json
```

The ported PR must no longer appear. If it still does, a commit was altered (author, date or
message): find it, redo the port, never "fix" it by amending.

## Adaptations after the port

Ported commits stay byte-for-byte as oca-port applied them, plus conflict resolutions. Anything
else (API changes for TGT, test fixes) goes in a separate commit:

```bash
# LOGDIR/<stamp>_adapt-msg.txt, written with the file-writing tool:
#   [FIX] MOD: adapt port to TGT
#
#   Conflicts resolved in: <files>
git commit -a -F "LOGDIR/<stamp>_adapt-msg.txt"
pre-commit run -a && git commit -am "[IMP] MOD: pre-commit auto fixes"   # only if it changed files
```

## Blacklisting a PR that must not be ported

Only when the PR is obsolete on TGT (fixed differently, code path gone) or a backport is declined,
and the run is allowed to record that (full mode, or the caller asked for it). oca-port commits
`.oca/oca-port/blacklist/MOD.json` with the reason, and future discovery runs skip the PR:

```bash
# LOGDIR/<stamp>_blacklist-answers.txt, written with the file-writing tool, one answer per line:
#   N
#   y
#   <reason on one line, e.g. fixed differently on TGT by #130>
oca-port SOURCE/SRC UPSTREAM/TGT MOD --upstream-org SRC_OWNER --repo-name SRC_REPO --destination BRANCH \
  < "LOGDIR/<stamp>_blacklist-answers.txt"
```

(put an `N` line and another `N` line first for each PR listed before it; nothing after the
reason line, since every extra line answers a later prompt). The blacklist commit
goes in a PR like a port; title `[TGT][IMP] MOD: oca-port blacklist #<n>`.

## Typical conflict causes and resolutions

| cause | resolution |
|---|---|
| manifest `version` differs | take TGT's current version string unchanged; drop the SRC bump hunk (the bot bumps at merge) |
| `README.rst` / `static/description/index.html` | oca-port skips them; regenerate with pre-commit |
| `attrs`/`states` in the fix, TGT is 17+ | rewrite as `invisible=`/`readonly=` expressions |
| `<tree>` in the fix, TGT is 18+ | use `<list>` |
| `name_get` / `_name_search` touched | re-implement in `_compute_display_name` / `_search_display_name` |
| `read_group` internals | check `_read_group` tuple API on TGT |
| i18n `.po` conflicts | take TGT's file during `am` (command below the table); translations are regenerated |
| tests use fixtures renamed on TGT | adapt test in the adaptation commit, mention it there |

Taking TGT's `.po` files during `am`, with the paths straight from git:

```bash
git diff -z --name-only --diff-filter=U -- 'MOD/i18n/*.po' | xargs -0 -r git --literal-pathspecs checkout --ours --
```

## Version in a port

The port PR does not bump the manifest: the OCA bot bumps it on TGT when the maintainer merges
with `ocabot merge <patch|minor|...>`. If a ported commit changed `"version": "18.0.1.2.1"`, the
conflict resolution keeps TGT's current version string (for example `"version": "19.0.1.0.0"`).
Never leave a SRC version string in a TGT manifest; pre-commit and CI do not catch it. State the
bump size (patch for fixes, minor for features) in the PR body so the merger picks the right
command. Only when the port carries `migrations/<version>/` scripts does the PR set the version by
hand, with a note to merge `nobump`.

## Backports

Same commands with SRC newer than TGT. Additionally: a backport must not introduce behaviour that
exists only on newer versions (new fields, new dependencies); if the fix relies on them, it is not
a backport candidate; log `blocked` with the reason. Backports of security fixes to versions still
supported by OCA are worth the effort; backports of features are usually declined by maintainers;
mention this in the plan.

## PR and cross-references

oca-port's own PR (title `[TGT][FW] ...`) is not used: push and open it per the run mode.

```bash
git push -u FORK_REMOTE BRANCH
# written with the file-writing tool, never with echo, printf or a heredoc:
#   LOGDIR/<stamp>_pr-title.txt, one line: [TGT][FIX] MOD: <original summary>
#   LOGDIR/<stamp>_pr-body.md
gh pr create --repo OWNER/REPO --base TGT --head HEAD_REF \
  --title="$(cat "LOGDIR/<stamp>_pr-title.txt")" --body-file "LOGDIR/<stamp>_pr-body.md" --draft   # drop --draft in full mode
# full mode only, and only when SRC_OWNER/SRC_REPO is OWNER/REPO (public actions stay in github)
gh pr comment <N> --repo OWNER/REPO --body "Forward-ported to TGT in #<new pr>"
```

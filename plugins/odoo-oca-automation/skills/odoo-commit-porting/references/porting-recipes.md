# Porting recipes

`SRC`/`TGT` versions, `MOD` module, `OWNER/REPO` upstream, `FORK` fork owner, `CHECKOUT` the local
checkout and `UPSTREAM` its remote for `OWNER/REPO`, both from `find-checkout` (odoo-task-core section 6).

## Finding unported work

```bash
# preferred: oca-port lists merged SRC PRs touching MOD that are missing on TGT (no changes made with --dry-run)
oca-port SRC TGT MOD --dry-run --verbose

# manual: commits on SRC touching MOD since the branches diverged
git log --oneline --no-merges UPSTREAM/TGT..UPSTREAM/SRC -- MOD
# and for each candidate, check whether TGT already carries it
git log UPSTREAM/TGT --grep="cherry picked from commit <sha>" --oneline
git log UPSTREAM/TGT --oneline --fixed-strings --grep="<subject without tag>" -- MOD

# the PR a commit came from
gh api "repos/OWNER/REPO/commits/<sha>/pulls" --jq '.[].number'
# merged PRs of SRC touching MOD, most recent first
gh pr list --repo OWNER/REPO --base SRC --state merged --search "MOD in:title" --json number,title,mergedAt,url --limit 50
```

Ignore: `[UPD]` bot commits, `Translated using Weblate`, `Update translation files`,
`[BOT] post-merge updates`, `[ADD] setup.py`, `[MIG]` commits of the source version itself.

## Cherry-picking

```bash
# CHECKOUT / UPSTREAM from find-checkout (odoo-task-core section 6): reuse the checkout already
# in the workspace; if it has uncommitted files, branch off in a worktree instead:
#   git -C CHECKOUT worktree add CHECKOUT/../REPO-TGT-port-MOD-pr<N> -b TGT-port-MOD-pr<N> UPSTREAM/TGT
# clone into work/REPO only when none exists (UPSTREAM is then origin)
cd CHECKOUT
git fetch UPSTREAM SRC TGT
git checkout -b TGT-port-MOD-pr<N> UPSTREAM/TGT
git cherry-pick -x <sha1> <sha2>            # original order
# conflict:
git status --short                          # UU files
# edit, then
git add <files> && git cherry-pick --continue
# a commit that is entirely irrelevant on TGT (e.g. only touches removed code):
git cherry-pick --skip                      # and say so in the PR body
```

Keep the trailer `(cherry picked from commit <sha>)`; it is how oca-port and reviewers detect
ports. When `-x` is lost because the commit had to be rewritten, add the trailer by hand.

## Typical conflict causes and resolutions

| cause | resolution |
|---|---|
| manifest `version` differs | take TGT's current version string unchanged; drop the SRC bump hunk (the bot bumps at merge) |
| `README.rst` / `static/description/index.html` | take TGT's version; regenerate with pre-commit |
| `attrs`/`states` in the fix, TGT is 17+ | rewrite as `invisible=`/`readonly=` expressions |
| `<tree>` in the fix, TGT is 18+ | use `<list>` |
| `name_get` / `_name_search` touched | re-implement in `_compute_display_name` / `_search_display_name` |
| `read_group` internals | check `_read_group` tuple API on TGT |
| i18n `.po` conflicts | `git checkout --theirs`? No: drop the `.po` hunk entirely, translations are regenerated |
| tests use fixtures renamed on TGT | adapt test, mention in the adaptation commit |

## Version in a port

The port PR does not bump the manifest: the OCA bot bumps it on TGT when the maintainer merges
with `ocabot merge <patch|minor|...>`. If the cherry-picked commit changed
`"version": "18.0.1.2.1"`, the conflict resolution restores TGT's current version string
(for example `"version": "19.0.1.0.0"`) and drops the hunk. Never leave a SRC version string in a
TGT manifest; pre-commit and CI do not catch it. State the bump size (patch for fixes, minor for
features) in the PR body so the merger picks the right command. Only when the port carries
`migrations/<version>/` scripts does the PR set the version by hand, with a note to merge `nobump`.

## Backports

Same mechanics, reversed. Additionally: a backport must not introduce behaviour that exists only
on newer versions (new fields, new dependencies); if the fix relies on them, it is not a backport
candidate; log `blocked` with the reason. Backports of security fixes to versions still supported
by OCA are worth the effort; backports of features are usually declined by maintainers; mention
this in the plan.

## PR and cross-references

```bash
git push -u fork TGT-port-MOD-pr<N>
gh pr create --repo OWNER/REPO --base TGT --head FORK:TGT-port-MOD-pr<N> \
  --title "[TGT][FIX] MOD: <original summary>" --body-file pr-body.md --draft
# full mode only
gh pr comment <N> --repo OWNER/REPO --body "Forward-ported to TGT in #<new pr>"
```

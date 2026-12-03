# OCA migration process (skeleton)

Based on the OCA/maintainer-tools wiki page "Migration to version X.0" (one page per version,
`https://github.com/OCA/maintainer-tools/wiki/Migration-to-version-<X>.0`). Fetch the page for the
target version once per run; it carries the version-specific notes that this file summarises.

Placeholders: `SRC` source version (18.0), `TGT` target version (19.0), `MOD` module, `REPO`
repo name, `OWNER/REPO` upstream slug, `FORK` fork owner, `CHECKOUT` the local checkout and
`UPSTREAM` its remote for `OWNER/REPO` (both from `find-checkout`, odoo-task-core section 6).

## 1. Find or create the checkout, then branch

Run `find-checkout` first (odoo-task-core section 6). Reuse a checkout of `OWNER/REPO` that is
already in the workspace; add a worktree from it only when needed; clone only when
none exists. `CHECKOUT`, `UPSTREAM` and `FORK_REMOTE` come from its output.

```bash
python .claude/skills/odoo-task-core/scripts/automation.py find-checkout --github OWNER/REPO --fork-owner FORK
# "use":      cd CHECKOUT                      # working tree must be clean for oca-port
# "worktree": git -C CHECKOUT fetch UPSTREAM TGT
#             git -C CHECKOUT worktree add --detach CHECKOUT/../REPO-TGT-mig-MOD UPSTREAM/TGT
#             cd CHECKOUT/../REPO-TGT-mig-MOD
# "clone":    gh repo clone OWNER/REPO work/REPO -- --branch TGT && cd work/REPO   # UPSTREAM=origin
git remote add fork https://github.com/FORK/REPO.git   # only when fork_remote was null
git fetch UPSTREAM SRC TGT
```

Do not create the `TGT-mig-MOD` branch yourself: oca-port creates it in step 2 (if it already
exists, oca-port asks whether to recreate it). oca-port also checks out a local `TGT` branch
first; if that fails because `TGT` is checked out in another worktree, run from that checkout
(when clean) or from a fresh clone.

Use `UPSTREAM/SRC` and `UPSTREAM/TGT` wherever the steps below refer to the upstream branches.

## 2. Bring the module with its history (oca-port, mandatory)

Always `oca-port`. Never `git format-patch | git am`, copying the folder or squashing: OCA tooling
recognises which SRC PRs a branch already contains by the commits oca-port brings over, and
reviewers reject a `[MIG]` PR without that history. If oca-port cannot be installed or run, stop
with `blocked` (`oca-port unavailable: <error>`). Checked against oca-port 0.25; read
`oca-port --help` when the installed version differs.

```bash
oca-port --help >/dev/null || pip install --user oca-port     # or: pipx install oca-port
export GITHUB_TOKEN="$(gh auth token)"
# read-only check, keep it in the log; expect "process": "migrate"
oca-port UPSTREAM/SRC UPSTREAM/TGT MOD --upstream-org OWNER --fetch --output json \
  > LOGDIR/<stamp>_oca-port-check.json
# migrate: answers "y" to "Migrate MOD from SRC to TGT?"; nothing past it on purpose
printf 'y\n' | oca-port UPSTREAM/SRC UPSTREAM/TGT MOD --upstream-org OWNER \
  --destination TGT-mig-MOD --verbose 2>&1 | tee LOGDIR/<stamp>_oca-port-run.log
git log --format='%h %an %ad %s' UPSTREAM/TGT..TGT-mig-MOD
```

The check output decides the next step:

| check output | meaning | next step |
|---|---|---|
| `{"process": "migrate", "results": {}}` | MOD can be migrated | run the migration |
| `{"process": "migrate", "results": {"blacklisted": true}}` | migration declined in `.oca/oca-port/blacklist/` | stop, `skipped`, quote the reason |
| `{}` | MOD already exists on TGT, nothing to port | stop, `skipped` |
| `{"process": "port_commits", ...}` | MOD exists on TGT, PRs are missing | stop, `skipped`; hand over to `odoo-commit-porting` |

What the migration run does, in order: creates `TGT-mig-MOD` from `UPSTREAM/TGT`, applies MOD's
SRC history with `format-patch | am -3 --keep`, runs `pre-commit run -a` and commits its changes
as `[IMP] MOD: pre-commit auto fixes`, runs `odoo-module-migrator` if installed (its changes stay
**uncommitted** and become part of the `[MIG]` commit in step 4; review every one of them), then
prints the remaining OCA steps. `Aborted!` at a later prompt is expected because no further
answers are given; check the branch with the `git log` above.

If `git am` stops on a conflict (rare; usually `.po` files), oca-port exits with a git error and
leaves the `am` session open: resolve and `git am --continue`, or `git am --skip` for a pure
`.po`/`.pot` patch, until `git status` shows no `am` session. Then make the pre-commit commit of
step 3 yourself, because oca-port stopped before it. Do not reword, squash or reorder the applied
commits: oca-port and maintainers match them against SRC by author, date and message. Bot and
Weblate commits in that history that the OCA squash rules allow merging are only **reported**
(`odoo-task-core/references/oca-conventions.md`, "Squash rules"); the user decides.

After this step the module exists on the branch with its SRC history, untouched.

## 3. Pre-commit commit

oca-port made it in step 2. Check it:

```bash
git show --stat HEAD               # "[IMP] MOD: pre-commit auto fixes", only formatting changes
git status --short                 # leftovers from odoo-module-migrator, if installed
```

If oca-port could not run pre-commit (not installed, hooks failed), run it by hand:

```bash
pre-commit install            # uses TGT branch .pre-commit-config.yaml
pre-commit run -a             # repeat until stable; it may fail on things step 4 will fix
git add -A MOD && git commit -m "[IMP] MOD: pre-commit auto fixes"
```

Some repos keep the historical message `[IMP] MOD: black, isort, prettier`; either is accepted.
If pre-commit cannot run on this machine, skip the commit, log it under **Blocked / needs human**,
and say so in the PR body.

## 4. Adapt the module

Apply `version-changes.md` for every version step. Always:

- `__manifest__.py`: `"version": "TGT.1.0.0"`, `installable: True`, drop keys gone in TGT.
- Delete `MOD/migrations/<versions older than TGT>/`.
- Grep for removed APIs listed per version and fix each occurrence.
- Views: run the version-specific view rules (attrs/states, tree/list, t-esc).
- JS/OWL: check `static/src` against the target web client.
- Tests: adjust imports and APIs; add `tracking_disable` if missing.
- `readme/CONTRIBUTORS.rst`: add the migrator with the version in brackets, e.g.
  `* Jane Doe <jane@example.com> (migration to TGT)`.
- `readme/HISTORY.rst`: only if the repo uses it.
- README regeneration: pre-commit hook `oca-gen-addon-readme` in most repos; otherwise
  `oca-gen-addon-readme --repo-name REPO --branch TGT --addon-dir MOD`.

Commit:

```bash
git add -A MOD && git commit -m "[MIG] MOD: Migration to TGT"
```

Extra fixes discovered during migration that also apply to SRC belong in a separate `[FIX]` PR
on SRC first (then ported); if they only make sense on TGT, add them as separate `[FIX]` commits
after the `[MIG]` commit in the same PR and mention them in the body.

## 5. Test

```bash
# with a local Odoo TGT checkout + database
python odoo-bin -d test_MOD -i MOD --test-enable --stop-after-init --addons-path=<paths>
# or with docker (example; adapt image/version)
docker run --rm -v "$PWD":/mnt/extra-addons odoo:TGT -d test -i MOD --test-enable --stop-after-init
```

Without a runnable Odoo, at minimum: `python -m py_compile` on all files, `xmllint --noout` on
XML, `pre-commit run -a`, and a careful read of every view against the target schema.

## 6. Push and PR

```bash
git push -u fork TGT-mig-MOD
gh pr create --repo OWNER/REPO --base TGT --head FORK:TGT-mig-MOD \
  --title "[TGT][MIG] MOD: Migration to TGT" --body-file pr-body.md --draft   # drop --draft in full mode
```

PR body template:

```markdown
Migration of `MOD` from SRC to TGT.

Part of #<migration issue number>

**Changes beyond the mechanical migration**
- <bullet per notable adaptation, e.g. "attrs replaced by invisible/readonly expressions">
- <ports of SRC PRs included or deliberately left out, with numbers>

**Testing**
- <tests run locally: yes/no; what CI should show>
```

Full mode only, if the module was unclaimed on the migration issue:

```bash
gh issue comment <migration issue> --repo OWNER/REPO --body "Working on MOD: #<pr number>"
```

## 7. After merge (not for the automation)

The OCA bot adds the module to the migration issue checklist and regenerates translations.
Nothing to do; note in **Follow-ups** which SRC PRs oca-port reported as not yet ported so a
`odoo-commit-porting` task can pick them up.

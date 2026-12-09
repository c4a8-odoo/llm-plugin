---
name: odoo-orchestrator
description: Work the Odoo/OCA automation queue on the tracker project configured in .odoo-automation.yml as a runner for one Odoo version - one issue per version at a time - take the topmost issue of the runner's version from the "AI Queue" stage, run the task skill its task block names (pr-review, code-review, module-migration, commit-porting, module-improvement) with the human feedback given since the last run, report the result on the issue and move it to "Human Review"; also triages free-text issues into a task block and keeps the board and issue states in sync. Use when the user asks to process, run or work the queue, start the next AI task, run the orchestrator, check what the AI should do next, or when a scheduled automation drives the tracker.
---

# Odoo automation orchestrator

The tracker (odoo-task-core section 2b) is a GitHub repository whose issues are the work items,
staged on a GitHub project. Humans are the gatekeepers; the AI only works on what a human put
into the AI Queue, and every AI result comes back to a human:

```
            human: review, comment, queue                 orchestrator: claim
   New ──────────────────────────────────▶ AI Queue ─────────────────────────▶ AI Working
    ▲                                         ▲                                     │
    │ new issues from people                  │ human: feedback, queue next step    │ run ends:
    │ and from task skills                    │                                     │ report on the issue
    │                                    Human Review ◀─────────────────────────────┘
    │                                         │
    │                                         │ human: no further action
    │                                         ▼
    └──────────────────────────────────────  Done (issue closed)
```

| stage | who moves it out | meaning |
|---|---|---|
| New | human | every issue starts here; a human reads it, comments, adjusts the task block, and moves it to AI Queue (or Done) |
| AI Queue | orchestrator | approved; the topmost item of each Odoo version runs next on that version's runner (drag to reorder) |
| AI Working | orchestrator | runs in progress; never more than one item per Odoo version |
| Human Review | human | the AI finished a step, asks questions, or failed; the human answers in a comment and moves it back to AI Queue, or to Done |
| Done | - | closed; nothing left to do |

Rules that hold in every run:

- **The AI never moves an issue to Done or out of Human Review**, never approves its own
  proposal, and never starts work on an issue that is not in AI Queue.
- **One run per Odoo version.** Every orchestrator run is a *runner* for one Odoo version (its
  `version` argument: the version its workspace and Odoo are set up for). It picks only issues
  of that version and starts a run only when AI Working holds no other issue of that version;
  runners of different versions work in parallel. An issue's version is the `version=` of its
  task block, the version the change lands on (the target of a migration or port), with
  aliases (`current`, `next`, ...) resolved through the configuration. Issues without a
  version (free text, or a block without `version=`) are picked only by a runner started with
  `triage=true`. The runner holds a local lock per version for the whole run, and its claim is
  checked again on the board (`tracker-claim`), so two runners of the same version on
  different machines cannot both start. A run ends with the issue in Human Review, whatever
  happened.
- **The task block is the contract.** The run executes the block's `skill` and `args` as they
  stand in the issue body when the issue reached AI Queue. The AI may write a *proposal* into
  it at the end of a run (`status: proposed`, mode at most `draft`); moving the issue to AI
  Queue is the human's approval. `mode=full` therefore only ever comes from a human.
- **Tracker writes are not task actions.** Moving cards, commenting on tracker issues, editing
  the task block and creating tracker issues are allowed in every task mode, `plan` included.
  Everything outside the tracker follows the mode of the task block.

`AUTOMATION` is the `odoo-task-core` helper
(`python "${CLAUDE_PLUGIN_ROOT}/skills/odoo-task-core/scripts/automation.py"`). It needs `gh` with
the `project` scope; when a call fails for a missing scope, stop and ask the user to run
`gh auth refresh -s project` (an interactive login only they can do).

## Arguments

| key | meaning | default |
|---|---|---|
| `version` | the runner's Odoo version (alias allowed): only issues of this version are picked; required | - |
| `triage` | also pick issues without a version (free text) for triage | `true` when `version` is the configuration's `current` version, else `false` |
| `runs` | how many queue items to process in this invocation, one after another; `all` until the queue is empty | `1` |
| `issue` | process this issue instead of the topmost; it must be in AI Queue and of the runner's version | - |
| `dry_run` | show what would run, change nothing | `false` |
| `sync` | run `tracker-sync` first | `true` |

## 1. Start

```bash
AUTOMATION config-show --check                # tracker section present and valid
AUTOMATION tracker-check                      # repo, project, stages, token scope
AUTOMATION tracker-sync                       # skip with sync=false; --dry-run with dry_run=true
AUTOMATION orchestrator-lock acquire --version <version> --timeout-hours <tracker.lock_timeout_hours>
```

Check first that the workspace fits the runner's version: `find-odoo` reports an `odoo-bin` of
that version (or the configuration's `workspace.odoo_bin` is one). A runner whose workspace runs
another version stops and says so; it would test against the wrong Odoo.

- No `tracker` in the configuration, no project, or missing stages: stop and point to the
  `odoo-config` skill.
- The lock is held (exit 3) and younger than the timeout: a run of this version is active on
  this machine. Stop without changing anything and say which issue it holds.
- `stale_holder` in the acquire output: an earlier run died. Handle it like an item left in AI
  Working (next step).

## 2. Recover interrupted runs

```bash
AUTOMATION tracker-next --version <version> [--triage]
```

`working` lists the issues of the runner's version in AI Working (with `--triage`, unversioned
ones count as their own group). Such an issue is a run that did not finish when it is the issue
of this machine's `stale_holder`, or when it has not been updated for longer than
`tracker.lock_timeout_hours` (`updated`). Otherwise a runner of the same version is still
working on it elsewhere: stop without changing anything. For each interrupted one: write a
run report (step 5) with status `interrupted`, what the local task log and the branch show
(`logs/<version>/<repo>/<module>/...`, `git log` of the branch named in the log), and move it
to Human Review. Never continue an interrupted run on your own: the human decides.

## 3. Pick and claim

```bash
AUTOMATION tracker-next --version <version> [--triage]   # next: topmost AI Queue item of this version
AUTOMATION tracker-issue --issue <n>
```

Take `next` (or the `issue` argument, which must be in AI Queue and of the runner's version).
Empty queue for this version: release the lock and report "queue empty for <version>" with the
counts per stage and version, the AI Queue issues of other versions (they wait for their
runner), and the issues waiting in New and Human Review (those need the user). Then claim it,
before any other work:

```bash
AUTOMATION tracker-claim --issue <n>              # exit 3: another issue of this version is in AI Working
AUTOMATION orchestrator-lock update --version <version> --issue <n>
```

A refused claim means another runner of the same version started first: stop without running
anything.

With `dry_run=true`, print the item, its task block and the feedback, and stop after releasing
the lock.

## 4. Run

From `tracker-issue`: `task` (the block), `feedback` (comments since the last run report,
oldest first), `runs` (earlier runs) and `last_run`.

- **No task block** (an issue a person wrote as free text): run a **triage** instead of a task.
  Work out which skill and arguments fit, write them into
  the block with `tracker-set-task --set skill=... --set "args=..." --set status=proposed`, ask
  in the report what the issue leaves open, and go to step 5. Triage changes nothing outside the
  tracker. A module the issue names is explicit and needs no scope check; modules you infer
  yourself (the issue names only a repository or a topic) are candidates: check them with
  `config-show --candidates ...` and propose only those in scope, listing the others in the
  report.
- **Task block**: check it before running.
  - `skill` must be one of `odoo-pr-review`, `odoo-code-review`, `odoo-module-migration`,
    `odoo-commit-porting`, `odoo-module-improvement` (both review skills together for "review
    this PR"); anything else goes back to Human Review with a question.
  - Scope: a `module` in the block is explicit (a human approved the block), so the scope is
    not applied: `config-show --module ...` only supplies the settings. A block without
    `module` (for example a PR review over the modules the PR touches) is a general task: the
    task skill checks those modules as `--candidates` and works only on the ones in scope.
  - Required inputs missing (odoo-task-core section 4): report them as questions.
- Run the skill with the block's `args` plus `tracker_issue=<owner/repo#n>`, and give it the
  `feedback` comments as the human's instructions for this run (answers to earlier questions,
  corrections, review remarks on the previous result). Feedback may narrow or redirect the work
  within the block's arguments; a mode or scope it asks for that the block does not contain
  needs the block changed first: ask for that instead of acting on the comment.
  Run it as its own task, in a fresh subagent when the runtime offers one (it keeps this
  context small), otherwise inline; wait for it to finish before doing anything else. The task
  skill follows `odoo-task-core` as usual: its own task log, mode rules and closing security
  review.
- Continue the earlier work, do not redo it: when `last_run` names a branch, draft PR or
  pending review, the next step builds on it (new commits on the same branch, the same PR).

## 5. Report and hand back

Write the run report from `assets/run-report.md` (`<!-- odoo-automation:run -->` first line):
what was done, the result with links (branch, PR, pending review, plan), questions, the proposed
next step, and the local log path. Security findings appear as counts plus links to their tracker issues (only a private or
internal tracker has them, odoo-task-core section 7); never their details. A plan-mode result (a markdown plan) goes into the collapsed
details of the report, so the human can review it on the issue.

```bash
AUTOMATION tracker-comment --issue <n> --run --body-file report.md
AUTOMATION tracker-set-task --issue <n> --set skill=<next skill> --set "args=<next args>" --set status=proposed
AUTOMATION tracker-move --issue <n> --stage human_review
```

Propose the natural next step: after a plan, the same task in `draft`; after a draft PR or
pending review, the step that addresses the review feedback (same branch) or `none` when the
human only needs to publish or merge; after questions, the same task again. Write `mode=draft`
at most, never `full`. When nothing is left to do, set `status=proposed` with
`skill: none` and say "move to Done if you agree" in the report.

Follow-up work the task found (for example source-version issues of a migration review, a port
to another version) becomes new tracker issues in **New** (odoo-task-core section 2b), each
linked from the report. They wait for a human like every other issue.

Then release or keep going:

```bash
AUTOMATION orchestrator-lock release --version <version>   # after the last run of this invocation
```

With `runs` > 1, go back to step 3 while the lock is still held. Stop early when a run failed in
a way that will repeat (gh or git unavailable, missing scope, broken checkout).

## 6. Final message

Per processed issue: number, title, the skill that ran, its status and the link to the report.
Then the board state: counts per stage and version, and the issues waiting for the user (New and Human
Review), oldest first.

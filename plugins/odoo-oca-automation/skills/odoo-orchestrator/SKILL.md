---
name: odoo-orchestrator
description: Work the Odoo/OCA automation queue on the tracker project configured in .odoo-automation.yml - one issue at a time - take the topmost issue from the "AI Queue" stage, run the task skill its task block names (pr-review, code-review, module-migration, commit-porting, module-improvement) with the human feedback given since the last run, report the result on the issue and move it to "Human Review"; also triages free-text issues into a task block and keeps the board and issue states in sync. Use when the user asks to process, run or work the queue, start the next AI task, run the orchestrator, check what the AI should do next, or when a scheduled automation drives the tracker.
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
| AI Queue | orchestrator | approved; the topmost item on the board runs next (drag to reorder) |
| AI Working | orchestrator | one run in progress; never more than one item here |
| Human Review | human | the AI finished a step, asks questions, or failed; the human answers in a comment and moves it back to AI Queue, or to Done |
| Done | - | closed; nothing left to do |

Rules that hold in every run:

- **The AI never moves an issue to Done or out of Human Review**, never approves its own
  proposal, and never starts work on an issue that is not in AI Queue.
- **One run at a time.** The orchestrator holds a local lock for the whole run and starts a run
  only when AI Working is empty. A run ends with the issue in Human Review, whatever happened.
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
| `runs` | how many queue items to process in this invocation, one after another; `all` until the queue is empty | `1` |
| `issue` | process this issue instead of the topmost; it must be in AI Queue | - |
| `dry_run` | show what would run, change nothing | `false` |
| `sync` | run `tracker-sync` first | `true` |

## 1. Start

```bash
AUTOMATION config-show --check                # tracker section present and valid
AUTOMATION tracker-check                      # repo, project, stages, token scope
AUTOMATION tracker-sync                       # skip with sync=false; --dry-run with dry_run=true
AUTOMATION orchestrator-lock acquire --timeout-hours <tracker.lock_timeout_hours>
```

- No `tracker` in the configuration, no project, or missing stages: stop and point to the
  `odoo-config` skill.
- The lock is held (exit 3) and younger than the timeout: another run is active. Stop without
  changing anything and say which issue it holds.
- `stale_holder` in the acquire output: an earlier run died. Handle it like an item left in AI
  Working (next step).

## 2. Recover interrupted runs

```bash
AUTOMATION tracker-list --stage ai_working
```

An item in AI Working at this point belongs to a run that did not finish. For each: write a
run report (step 5) with status `interrupted`, what the local task log and the branch show
(`logs/<version>/<repo>/<module>/...`, `git log` of the branch named in the log), and move it
to Human Review. Never continue an interrupted run on your own: the human decides.

## 3. Pick and claim

```bash
AUTOMATION tracker-list --stage ai_queue      # board order: the first item is next
AUTOMATION tracker-issue --issue <n>
```

Take the first item (or the `issue` argument). Empty queue: release the lock and report "queue
empty" with the counts per stage, and the issues waiting in New and Human Review (those need
the user). Then claim it, before any other work:

```bash
AUTOMATION tracker-move --issue <n> --stage ai_working
AUTOMATION orchestrator-lock update --issue <n>
```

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
AUTOMATION orchestrator-lock release          # after the last run of this invocation
```

With `runs` > 1, go back to step 3 while the lock is still held. Stop early when a run failed in
a way that will repeat (gh or git unavailable, missing scope, broken checkout).

## 6. Final message

Per processed issue: number, title, the skill that ran, its status and the link to the report.
Then the board state: counts per stage and the issues waiting for the user (New and Human
Review), oldest first.

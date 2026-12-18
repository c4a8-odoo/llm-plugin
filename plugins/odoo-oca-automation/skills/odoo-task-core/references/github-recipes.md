# GitHub recipes per mode

All commands use the authenticated `gh` CLI. `OWNER/REPO` is the `github` argument (default
`OCA/<repo>`, for example `OCA/project`; a company fork or own repository works the same way),
`N` the PR or issue number. Every command that changes
something on GitHub belongs in the task log with the resulting URL.

## Read-only (allowed in every mode)

```bash
# PR metadata, files, existing reviews and comments
gh pr view N --repo OWNER/REPO --json number,title,body,author,state,isDraft,baseRefName,headRefName,headRepositoryOwner,url,files,commits,reviews,comments,labels
gh pr diff N --repo OWNER/REPO                       # unified diff
gh pr checks N --repo OWNER/REPO                     # CI + runboat status
gh api repos/OWNER/REPO/pulls/N/comments             # existing inline review comments
gh api repos/OWNER/REPO/pulls/N/reviews              # existing reviews (look for state PENDING of your own user)
gh api user --jq .login                              # who am I

# find related work
gh pr list --repo OWNER/REPO --state all --search "[MIG] MODULE in:title" --json number,title,state,url,headRefName
gh issue list --repo OWNER/REPO --search "Migration to version 19.0 in:title" --json number,title,url
# when github is a fork: the same searches in its parent (and in source_github) are read-only context
gh api repos/OWNER/REPO --jq .parent.full_name
gh issue view N --repo OWNER/REPO --json title,body,comments

# fetch a PR head into the local checkout without touching upstream
git -C CHECKOUT fetch UPSTREAM pull/N/head:pr-N
```

## Local checkout and fork (draft and full)

`CHECKOUT`, `UPSTREAM`, `SOURCE` and `FORK_REMOTE` come from `find-checkout` (odoo-task-core
section 6). Reuse the checkout already in the workspace (a submodule counts) and its remote
names; clone only when none exists. `WORK` is `work_root` (default `work`).

```bash
AUTOMATION find-checkout --github OWNER/REPO [--source-github SRC_OWNER/SRC_REPO] [--fork FORK_OWNER/FORK_REPO | --fork-owner FORK_OWNER]
# run every "command" of checkout.missing_remotes first (adds UPSTREAM, SOURCE or FORK_REMOTE)

# action "use": existing clean checkout (possibly a submodule on a detached HEAD), work in it
git -C CHECKOUT fetch UPSTREAM 19.0
git -C CHECKOUT checkout -b 19.0-mig-MODULE UPSTREAM/19.0

# action "worktree": existing checkout has uncommitted files; leave it alone and branch off in a worktree
git -C CHECKOUT fetch UPSTREAM 19.0
git -C CHECKOUT worktree add WORK/REPO-19.0-mig-MODULE -b 19.0-mig-MODULE UPSTREAM/19.0
#   from here CHECKOUT means the new worktree folder; it shares the remotes of the original repo

# action "clone": no checkout of OWNER/REPO in the workspace
gh repo clone OWNER/REPO WORK/REPO -- --branch 19.0           # CHECKOUT=WORK/REPO, UPSTREAM=origin
git -C WORK/REPO checkout -b 19.0-mig-MODULE origin/19.0

# fork remote: only when fork_remote was null and fork is not OWNER/REPO itself
gh repo fork OWNER/REPO --clone=false                       # once; no-op if the fork exists
git -C CHECKOUT remote add fork https://github.com/FORK_OWNER/FORK_REPO.git   # FORK_REMOTE=fork
# ... work, pre-commit, commit ...
# no internal links in what becomes public (odoo-task-core 6.4); exit 1: reword the commits first
AUTOMATION public-check --github OWNER/REPO --commits UPSTREAM/19.0..HEAD --checkout CHECKOUT
git -C CHECKOUT push -u FORK_REMOTE 19.0-mig-MODULE
```

`HEAD_REF` below is `FORK_OWNER:BRANCH` when pushing to a fork, and plain `BRANCH` when
`fork` = `github` (the branch lives in OWNER/REPO itself).

Never stash, reset, commit or switch branches in a checkout that has uncommitted files you did
not create in this run. In a submodule, never commit or update the superproject's pointer.

Never push to a version branch of `UPSTREAM` or `SOURCE` and never force-push a branch you did not create in this run.

## Pull requests

Every body, comment and review payload below goes through `public-check` first (odoo-task-core
6.4, "No internal links in public PRs"): no tracker issue, project board, private repository,
task log or local path in it, not even as plain text.

```bash
AUTOMATION public-check --github OWNER/REPO --body-file pr-body.md   # also for comment.md and review.json
# draft mode
gh pr create --repo OWNER/REPO --base 19.0 --head HEAD_REF \
  --title "[19.0][MIG] MODULE: Migration to 19.0" --body-file pr-body.md --draft
#   the body of a draft PR names people as plain text only ("To notify when ready: login1, login2"),
#   never "@login1": GitHub sends notifications for mentions in drafts too
# full mode: same without --draft (body may @mention directly), or promote an existing draft
#   then link the PR with the tracker issue it was made for (any mode; odoo-task-core 6.4)
AUTOMATION tracker-link --issue TRACKER_N --pr https://github.com/OWNER/REPO/pull/N
gh pr ready N --repo OWNER/REPO
#   after promoting a draft, ping the people from its "To notify when ready" line in one comment
gh pr comment N --repo OWNER/REPO --body "Ready for review. @login1 @login2"
gh pr comment N --repo OWNER/REPO --body-file comment.md         # full only
gh issue comment N --repo OWNER/REPO --body "..."                # full only (e.g. claim a module on the migration issue)
```

## Reviews

Inline comments need `path`, `line` (line number in the new file, inside a diff hunk) and
`side: "RIGHT"`; for a range add `start_line`. Use ```suggestion fences for concrete replacements.
Put the review payload in a JSON file:

```json
{
  "commit_id": "<head sha from gh pr view --json commits>",
  "body": "Needs changes. blocker: ... Suggested merge: `ocabot merge patch`.",
  "comments": [
    {"path": "partner_firstname/models/res_partner.py", "line": 42, "side": "RIGHT",
     "body": "`sudo()` here bypasses record rules; reading `partner_id` with the current user is enough.\n\n```suggestion\n        partner = self.partner_id\n```"}
  ]
}
```

```bash
# draft mode: PENDING review, visible only to you until submitted
gh api --method POST repos/OWNER/REPO/pulls/N/reviews --input review.json

# full mode: submit directly (event COMMENT | REQUEST_CHANGES | APPROVE)
#   APPROVE only when allow_approve=true was passed; REQUEST_CHANGES only when allow_request_changes=true was passed
gh api --method POST repos/OWNER/REPO/pulls/N/reviews --input review.json -f event=COMMENT

# full mode: submit a pending review left by an earlier draft run
gh api --method POST repos/OWNER/REPO/pulls/N/reviews/REVIEW_ID/events -f event=COMMENT -f body="..."
```

GitHub allows one pending review per user per PR. If `gh api .../reviews` shows a PENDING review
of your own user from an earlier run, either submit it (full) or delete and recreate it (draft):
`gh api --method DELETE repos/OWNER/REPO/pulls/N/reviews/REVIEW_ID`.

## Our own pending review (implementation runs on an existing PR)

odoo-task-core 6.5. A pending review is visible only to its author, so what these commands
return is always ours. Read and save it before any change; delete only after the push.

```bash
ME=$(gh api user --jq .login)
# the pending review of ours, if any (at most one per user per PR)
gh api repos/OWNER/REPO/pulls/N/reviews \
  --jq ".[] | select(.state==\"PENDING\" and .user.login==\"$ME\") | {id, node_id, body}"
# its comments: id, path, line (null when outdated), original_line, body, diff_hunk
gh api repos/OWNER/REPO/pulls/N/reviews/REVIEW_ID/comments > "$LOG/<stamp>_pending-review.json"
#   save the review itself next to it (or in the same file) so the body is kept too

# after the push: delete one resolved comment
gh api --method DELETE repos/OWNER/REPO/pulls/comments/COMMENT_ID
#   if the REST call refuses a pending comment, use its node_id:
gh api graphql -f query='mutation($id:ID!){deletePullRequestReviewComment(input:{id:$id}){clientMutationId}}' -f id=COMMENT_NODE_ID

# every comment resolved and nothing open in the body: delete the whole pending review
gh api --method DELETE repos/OWNER/REPO/pulls/N/reviews/REVIEW_ID

# comments remain and the body is an automation summary: rewrite its counts and its findings
# without a diff line to what remains; keep the model line
gh api --method PUT repos/OWNER/REPO/pulls/N/reviews/REVIEW_ID -f body="Needs changes. ..."
```

Never call `.../reviews/REVIEW_ID/events` (submit) from an implementation run. Delete only
comments listed under the pending review (their `pull_request_review_id` is `REVIEW_ID`) and
only a review whose state is `PENDING`.

## Writing good review comments

- One finding per comment, anchored to the line that should change.
- Lead with the consequence ("this recomputes on every line change"), then the fix.
- Prefix the severity the maintainers should feel: `blocker:`, `should:`, `nit:`.
- Do not comment on formatting pre-commit enforces, and do not repeat an existing comment; reply
  to it instead if you add information.
- The summary body states the overall verdict, counts the inline comments by severity, and ends
  with the model line, in two to six lines (for PR reviews it is the TL;DR part 2 from
  `odoo-pr-review` / `odoo-code-review` / `odoo-test-review`, see `pr-review-frame.md` 9.3).
  Anything tied to a file and line is an inline comment and is not repeated in the summary.
- Findings without a line in the diff (commit messages, missing CI job, PR body) go into the
  summary body as one short list, not as inline comments on an arbitrary line.

## Combined runs: one review from two skills

When `odoo-pr-review` runs before `odoo-code-review` on the same PR, only the last skill
creates the GitHub review. The first skill writes its `comments` array to
`<stamp>_pr-review-comments.json` in the log folder; the second merges it into its own payload:

```bash
# review.json holds the code review payload; merge the stored structural comments into it
jq --slurpfile pr "$LOG/<stamp>_pr-review-comments.json" \
   '.comments += $pr[0]' review.json > merged.json
gh api --method POST repos/OWNER/REPO/pulls/N/reviews --input merged.json            # draft: PENDING
gh api --method POST repos/OWNER/REPO/pulls/N/reviews --input merged.json -f event=COMMENT   # full
```

The stored file is the bare JSON array of comment objects (`path`, `line`, `side`, `body`),
nothing else. The body of the merged review is the combined TL;DR part 2: the verdict with the
comments of both skills counted by severity, the findings without a diff line, the bump size,
the model line.

When `odoo-test-review` runs as well, it is the last skill (`pr-review-frame.md` 9.5, "With
the test review"): the code review stores the merged array as
`<stamp>_code-review-comments.json` instead of posting, and the test review merges that file
into its own payload the same way (`--slurpfile prev "$LOG/<stamp>_code-review-comments.json"
'.comments += $prev[0]'`) before creating or submitting the one review. Its body counts the
comments of all three skills and adds its own findings without a diff line after the others.
- Never include anything from the local security review beyond what is directly visible in the
  diff and safe to state publicly (for example "missing access rule" is fine; an exploit path is not).
  The comments the security review hands back for findings the PR introduced (`pr-review-frame.md`
  9.6) are already worded that way: add them to the payload as they are.

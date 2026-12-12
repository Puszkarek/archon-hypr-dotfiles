---
name: rite-requested-changes
description: Handle the review comments left on a PR we own. Apply the simple fixes locally as one request(x) commit per comment, reply to the comments after the user pushes, then handle the rest one by one when the user asks. Use when the user types /rite-requested-changes or asks to apply, address or answer the review comments on their PR.
argument-hint: "[PR number | branch] [comment numbers]"
---

# Requested changes

Apply the changes reviewers asked for on a PR we own, then answer them.

Never push, force-push, pull or rebase. The user reviews the commits and pushes them.

The user decides every step after the first one. Do only what they ask. Don't offer next steps, ask about pending comments, suggest changes or analyze comments they didn't ask about. They ask what's missing when they're ready.

## Flow

1. **You apply the simple fixes and commit them.** Then report and stop.
2. **The user reviews the commits.** In the meantime they may ask for something, like a reply in `COMMENTS.md`. Do just that.
3. **The user pushes and asks you to reply** to the comments. See [Reply](#reply).
4. **The user asks what's missing.** List the open comments left, then handle the ones they pick one by one. See [The rest](#the-rest).

## Gather

1. Find the PR: `$ARGUMENTS`, or `gh pr view` for the current branch. Its branch must be checked out, with a clean working tree, and not behind `origin`. If any of that isn't true, stop and tell the user.
2. List the review threads in the order they were opened:

   ```sh
   gh api graphql -F owner=<owner> -F name=<repo> -F number=<pr> -f query='query($owner:String!,$name:String!,$number:Int!){repository(owner:$owner,name:$name){pullRequest(number:$number){reviewThreads(first:100){nodes{isResolved isOutdated path line comments(first:50){nodes{databaseId author{login} createdAt url body}}}}}}}' --jq '.data.repository.pullRequest.reviewThreads.nodes | sort_by(.comments.nodes[0].createdAt) | to_entries[] | "\(.key + 1) resolved=\(.value.isResolved) id=\(.value.comments.nodes[0].databaseId) last=\(.value.comments.nodes[-1].author.login) \(.value.path):\(.value.line)"'
   ```

   - A comment's number `x` is its thread's position in that list, counting from 1. Resolved threads and bot comments count too, so the numbers stay the same between review rounds.
   - Handle only open threads whose last comment isn't the user's. If `$ARGUMENTS` names numbers, handle only those.
   - Bot threads (like `github-actions` or `unvoid-reviewer`) get fixes only, never a reply or a `COMMENTS.md` entry. The one exception is a fix that isn't a commit, like a PR description edit: the bot can't resolve that thread on its own, so it gets a short reply.
3. Read each thread and the code it points at, enough to tell whether it's simple. Read a style guide it cites and check that the cited line really says that.
4. Use `gh` (it has a built-in `--jq`). If a CLI tool is missing, ask the user to install it. Don't write scripts as a workaround.

## Simple fixes

A simple fix is a style guide fix or a small, clear change, like a rename, an import, a cast to drop or a reviewer's suggestion block. Anything else waits for [The rest](#the-rest): a change across many files, a design choice, a question, or something you're not sure should change.

Apply all the simple ones and commit each on its own. Then report only what you committed, with the checks, and stop. Don't list or describe the comments left.

## Commits and checks

- Each commit is `request(x): <summary>`, with no trailers. One commit per comment. When one change answers two comments, commit it under the first number and say so.
- Follow the style guides in every change.
- Validate only what covers the change: the type check and focused tests for the changed specs. Don't run `pnpm format` or lint, since the pre-commit hook formats staged files. Don't claim checks you didn't run.
- If the user says revert, revert right away and don't finish the change.

## Replies

- A plain `done - <commit link>`, all lowercase, has no draft.
- Every other reply goes in `COMMENTS.md` at the repo root (never the scratchpad) for the user to review. That includes a done with anything after the link. If `COMMENTS.md` already holds entries for another PR, ask before writing to it.
- The file starts with `# Comments`. Each entry is a `#### x. <file>:<line>` heading, then the reply exactly as it would be posted, as plain text. Nothing else: no quote of the reviewer's comment, no link to it, no code fence around the reply. Write `<sha_link>` where a commit link goes, it's filled in when posting.
- Follow the "Replies to a reviewer" rules in `~/.claude/CLAUDE.md`, and read `~/grimoire/desires/archon-hypr-dotfiles/.claude/examples/github/review-replies.md` first.

## Reply

When the user has pushed and asks you to reply:

1. `git fetch`, and find each `request(x)` commit on `origin/<branch>` by its subject. The user may have amended or squashed them, so the shas can change. If a commit isn't there, leave its reply out and say so.
2. Re-read `COMMENTS.md`, since the user may have edited or deleted entries.
3. On each fixed comment's thread, post its `COMMENTS.md` entry if it has one, with `<sha_link>` filled in, or else `done - https://github.com/<owner>/<repo>/pull/<pr>/commits/<10-character sha>`. Use `gh api repos/<owner>/<repo>/pulls/<pr>/comments/<id>/replies -f body=…`. Remove each posted entry from the file.
4. Never resolve threads.
5. Report the link of every reply posted.

## The rest

When the user asks what's missing, list the open comments left: the number, `file:line` and one short line each. Then wait for the ones they pick.

Handle them one by one. Read the comment in depth only now: answer a question with what you checked (run it, measure it or read the code), and say when a change would break something, change the design or belong to another issue. Apply the change and leave it uncommitted for the user to review. Commit it only after the user OKs it, with any edits they made.

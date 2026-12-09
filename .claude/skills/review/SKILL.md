---
name: review
description: Review a PR (number, branch, or the current branch) against docs/style-guides/ and its linked issue, and write review comments to local .md files for the user to pick from. Use when the user types /review or asks to review a PR or branch.
argument-hint: "[PR number | branch] [extra focus]"
---

# Review

Only review. Don't run tests, don't fix code, don't post, comment, or push anything unless the user asks. Stick to what was asked, and don't add detail nobody asked for.

## Gather

1. Find the PR: `$ARGUMENTS`, or `gh pr view` for the current branch. Read its title, description, author, assignee and diff (`gh pr diff`). Include the latest WIP commits.
2. Read the linked issue (`Closes #…`) and any parent issue. Note what the issue asked for. If there's no `Closes`, look for related PRs and issues and say so.
3. Read every file in `docs/style-guides/` that applies to the changed files, plus `docs/style-guides/comment-patterns.md`. Keep the line numbers: comments cite them.
4. Use `gh` (it has a built-in `--jq`). If a CLI tool is missing, ask the user to install it. Don't write scripts as a workaround.

## Check

- **Style guides**: every changed file against the matching guide.
- **Tests**:
  - Deterministic: no `if`, ternary, `?.` or `??`. Use `assert` from `node:assert/strict` instead.
  - No `Date.now()` without `vi.setSystemTime`.
  - Read every test line before calling them deterministic.
  - Each test belongs to the unit named by its file.
- **Scope**: does the change match the issue?
  - Split "bug the PR introduces" from "expected result of what the issue asked for".
  - Skip anything already in `alpha`.
  - Flag work that belongs to another issue or PR.
- **Bugs**:
  - Real flows that could break, like an API that never replies, or a modal that never closes.
  - Say whether it's a proper fix or a workaround, compared with how it worked before.
  - Flag options or behavior the PR removed silently (like a custom query that was accepted before).
- **Design**: the code is the source of truth, not Figma. Never suggest something that changes the current design. If it's a design call, write "might be worth checking with design if …".
- **CSS**: points backed by `css-patterns.md` are `M:`. Others are `C:`.
- **PR hygiene**:
  - The title is `type(#issue): …` with the issue number, never a PR number. PRs are mentioned in the description.
  - Check the title against the validator CI runs (under `.github/scripts/`) and its tests, not the PR template's wording. Only flag what the validator rejects. It allows a leading tag copied from the issue title, like `[BUG]:`.
  - The description is accurate and has a `Closes` line.
  - Name problems that break CI rules in `.github/`. Read the script or workflow that enforces a rule before citing it.
- **Failed CI**, if asked: `gh run view`. Say whether failures touch the PR's changes, whether they're core, and compare with the latest `alpha` run.

For each possible bug, give simple repro steps the user can follow by hand. Say if network throttling is needed.

## Write the comments

Put them in local files at the repo root (never the scratchpad), numbered uniquely across all files:

- 15 comments or fewer: one `COMMENTS.md`, grouped under `## Testing`, `## Style guides` and `## General` headings.
- More than 15: split by type into `TESTING.md` (test-patterns only), `STYLE.md` (other style guides) and `GENERAL.md` (other improvements).
- Always separate: `MANUAL.md` for things the user must check by hand, with steps. Things to check with design or the author also go there when the user asks.

Each entry: number, `file:line`, then the comment exactly as it would be posted.

Comment rules (see [examples.md](examples.md) for real ones the user posted):

- Starts with `M:`, `C:`, `Q:` or `S:` (letter plus colon). Never "Nit". Ask if unsure.
  - `M:` certain it can really break (like a test that passes vacuously), or backed by `css-patterns.md` or a test-patterns rule.
  - `S:` suggested code change, when the author might have a reason.
  - `C:` concern or remark, even low priority (start with "low priority" if unsure it can happen in a real flow).
  - `Q:` only a real question the author must answer ("intentional?").
- Every comment opens with what we can or should do, then the details on the next lines, even without a style guide.
- After the prefix, every line starts in lowercase: `M: tests shouldn't …`, never `M: Tests shouldn't …`.
- When a style guide backs it, write what we can or should do, then ``(see `<file>.md:<line>`)`` with the filename only (no `docs/style-guides/` path), then any details: ``M: we can move this test to a `foo.test.ts` (see `test-patterns.md:8`), it checks `foo` and not the handler``. Never explain the rule itself, the file reference is there so the author can read it. Never open with "See".
- Never use the word "drop". Say "remove" or name the change.
- Code changes go in a ` ```suggestion ` block covering the exact lines. Then add a line for anything else it needs, like "It needs `import assert from 'node:assert/strict'` at the top".
- Short. One thought per line, blank line between lines. Never a paragraph.
- Casual, neutral, friendly, plain everyday words (no "drifted", "in sync", "bit tangled", "sort out"). No periods anywhere. No thanks.
- Stands on its own: name the code, never "same as above" without a link. One topic per comment, unless the user asks to group them.
- Rephrase the user's idea; don't paste their exact words back.
- Only state facts you checked. Never mention recordings, screenshots or toasts that don't exist. When the user attaches recordings, rename them, put the reference in the comment, and add a short description.

## Report

Lead with a short summary: counts per file and the top risks. If asked whether it's ready to merge, answer yes or no first. Name issues and PRs by title, with a number only in a link.

Then wait. When the user picks comments by number:

- Re-read the local files first. The user may have deleted or edited comments, so post only the entries that are still there, with their current text. "All" means every entry left in the files, not the original list, minus any the user leaves out.
- Add them to a pending GitHub review (`gh api` with the file and line) and remove them from the local file.
- Standalone PR comments, PR description or title edits only when asked, and only on the exact target named (PR, not issue).
- Show any message here for review before posting. Link PRs and issues instead of "both" or "whoever merges".
- Re-check every fact before posting.

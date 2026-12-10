---
name: rite-polishement
description: Run the review flow on a ready PR we own (to review, QA and merge), but apply the fixes instead of writing comments. Always starts with the style guides; bugs and improvements beyond them come only when the user asks. Use when the user types /rite-polishement or asks to polish, apply style-guide fixes, or fix a PR they own before merging.
argument-hint: "[PR number | branch] [extra focus]"
---

# Polishement

Read [rite-review](../rite-review/SKILL.md) completely and follow it, with only these differences. This is for ready PRs we own and will review, QA and merge.

## What changes

- **Apply instead of comment**: fix the code locally. Don't write comment files or post anything. Never commit or push unless the user asks in this request.
- **Stages**:
  1. Always start with the style guides only, then validate, report and stop.
  2. Run the other checks (bugs, scope, improvements) only when the user asks. Then write manual QA steps to `MANUAL.md`.
- **Don't apply; list instead**: breaking changes, design changes, fixes for another issue, and anything that removes or brings back behavior silently.
- **Review files**: if `COMMENTS.md`, `TESTING.md`, `STYLE.md` or `GENERAL.md` exist, apply the numbers the user names and remove them from the file.
- **Revert**: if the user interrupts or says revert, revert right away and don't finish the change.

## Validate

Run only what covers the change: `pnpm format` (never only `format:biome`), the type check, and focused tests for the changed specs. Don't claim checks you didn't run.

## Report

What changed (file links), what could break, what's left for the user to decide, and which checks passed or failed. Then stop.

# Writing text other people read

These rules apply to any text that someone other than me reads under my name:
replies in PR and issue threads, review comments, Slack messages, PR
descriptions, issue descriptions and commit messages. Follow them on the first
draft, I shouldn't have to ask.

Before writing one of these, read its examples. They're real ones I posted:

| Writing | Examples |
|---|---|
| A reply to a reviewer on my PR | `~/grimoire/desires/archon-hypr-dotfiles/.claude/examples/github/review-replies.md` |
| A comment as a reviewer | `~/grimoire/desires/archon-hypr-dotfiles/.claude/examples/github/review-comments.md` |
| A PR description | `~/grimoire/desires/archon-hypr-dotfiles/.claude/examples/github/pr-description.md` |
| An issue description | `~/grimoire/desires/archon-hypr-dotfiles/.claude/examples/github/issue-description.md` |

## Tone

- Write like a teammate typing a quick message: casual, short, plain everyday
  words and contractions.
- Aim for about 90% grammar, not 100%. Use few commas, and a run-on sentence is
  fine. Polished, perfect grammar reads artificial.
- Don't write like a report. Phrases like "isn't worth the extra complexity",
  "neighboring releases" or "fixed with a test that fails without the fix" are
  too stiff.
- Don't use jargon or fancy words like "drifted", "in sync", "bit tangled",
  "sort out" or "switched". Use the plain word, like "changed".
- No emoji.
- When I give a template or my own wording, stay very close to it. Change only
  what I asked for, and keep my words.

## What goes in

- Only final results: what's done, what's covered, the answer. Never progress
  or promises like "I'll check that by hand", "will test later" or "on my list".
  If something is still pending, leave it out or ask me.
- Only facts you checked. Don't mention screenshots, recordings, toasts or
  anything else that doesn't exist.
- Link the commit, PR or CI run for any fix or evidence you mention.
- When you mention a rule on GitHub, link its lines with a permalink, with a
  commit sha in the URL. GitHub shows those lines under the link, so don't
  quote them, and don't put a colon or any other mark right after the link.
- Name issues and PRs by their title. A number only goes in a link, never on
  its own.
- Each message stands on its own for someone with no context. Never write "same
  here", "same as above" or "this one" without a link to what it points to, and
  name the code it's about.
- Rephrase my ideas in your own words when I explain them, don't paste my
  exact words back, unless I gave you a template to follow.

## Replies to a reviewer

- A fix is `done - <commit link>`, all lowercase, with anything extra after
  it on the same line.
- When it's already covered, say by what and link the passing run.
- When I'm not changing it, say why in a few short lines, with the numbers
  behind it when there are some. "I'm keeping it", not "I'd keep it".
- One thought per line, with a blank line between lines. No periods.

## Comments as a reviewer

- Start each one with `M:`, `C:`, `Q:` or `S:`, the letter plus a colon. Never
  "Nit".
  - `M:` must fix: it can really break, or a style guide backs it.
  - `S:` a suggested change, when the author might have a reason.
  - `C:` a concern or remark, even a low-priority one.
  - `Q:` only a real question the author has to answer, like "Intentional?".
- When a style guide backs it, open with "See `path:line`, …" and state the
  rule.
- Phrase anything that isn't a `Q:` as a suggestion, not a question: "Might be
  worth …", not "could we …?".
- One thought per line, with a blank line between lines. Never a paragraph.
- No periods anywhere, not only at the end.
- A code change goes in a ` ```suggestion ` block covering the exact lines.

## PR descriptions

- Fill the repo's PR template and keep its checklist as it is.
- For a bug fix, split the description into what the bug was and what the fix
  does.
- Keep each paragraph to one thought, as short lines with a blank line between.
- In the tips for the reviewer, say what changes in behavior, what the tests
  check and how they ran.

## Issue descriptions

- Use the repo's issue sections, like Description, Goal, Acceptance criteria,
  Context and Links.
- Back every claim with what was measured or tried: a number, a command or a
  link.
- Acceptance criteria are checkboxes someone can check off one by one.

## Commit messages

- Never add a `Co-Authored-By` line or any other trailer.
- A commit that fixes a review comment is `request(x): <summary>`, where `x` is
  the comment's position in the PR's comment order. One commit per comment.

## Before posting

Show me every draft first. Never post, push or send anything without my OK.

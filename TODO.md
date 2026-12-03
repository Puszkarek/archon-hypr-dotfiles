# Archon Grid Theme — Remaining TODOs

All colors must come verbatim from `vscode-theme/themes/color-theme.json` (no white/pale colors). Always inspect the live DOM via DevTools and override native classes/tokens only—no custom workarounds or JS bundle hacks.

## Slack (`slack/archon-grid.css`)

- [ ] **Send + Schedule split button divider**
  - Verify the vertical white hairline between Send and Schedule is `#1c1c24` after running `python3 slack/apply-theme.py`; if still visible, inspect the exact divider element in Slack DevTools.

- [ ] **`@` mention / autocomplete list hierarchy**
  - Online users: `#24bd5c` display name + `#26be5e` active dot (`●`).
  - Offline / away users: subtle green (`#24bd5c75`) for both display name and `○` ring (no white, no red).
  - Deactivated users: subtle red (`#ff6b6b` muted), overriding Slack's native grayscale filter on unselected row text so it renders subtle red instead of grey.
  - Selected row: `#ffa96b34` background, `2px solid #ffa96b` left bar, `#ffa96b` primary name and `[Enter]` badge.
  - Secondary name / handle: `#299a82` muted teal (or decide whether to hide duplicate secondary names in the `@` list).
  - Custom status text: `#36d6c3` cyan (distinct from names, zero white).
  - `Not in channel` label: inspect exact native class in DevTools and style in subtle muted orange (`#ffa96b99`).

- [ ] **Files / Canvas screen**
  - Inspect exact native Canvas / Quip classes in DevTools (do **not** target `[role="document"]`, which matches chat messages and forces hover-only reply `>` arrows to stay visible).
  - Style Canvas headings & body (`#24bd5c`), bold text (`#ffa96b`), links (`#5494fc` → `#ffa96b` hover), and callout boxes (`#1c1c24` surface, `1px solid #24bd5c`, `3px solid #ffa96b` left accent—replacing muddy olive boxes).
  - Style unchecked Canvas checkboxes with `#1c1c24` fill and `1px solid #24bd5c` outline (`#ffa96b` hover), plus `#24bd5c75` strikethrough on completed checklist items.

- [ ] **Startup 1-second old-color boot flash**
  - Update Slack's native saved workspace theme (**Preferences → Themes**) so the server-rendered pre-hydration boot skeleton stops using the old olive (`#283200` / `#1a1f0c`) colors.
  - If any pre-hydration element still flashes `#1a1d21`, inspect its exact native class in DevTools (keep `slack/apply-theme.py` CSS-only; no `body:not(:has(...))` overlays).

- [ ] **Slack menubar color (`File Edit View...`)**
  - Optional: either hide the native menubar in Slack or align it with Slack's `#1c1c24` header color cleanly.

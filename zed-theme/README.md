# Archon Grid — Zed Theme

A 1:1 Zed port of the **Archon Grid** VS Code theme (`vscode-theme/themes/color-theme.json`) and design tokens (`documentation/design.css`).

## Files in this folder

- `archon-grid.json` — The **Archon Grid** Zed theme (all 190 non-deprecated `style` keys + all 46 syntax tokens).
- `one-dark-all-keys.json` — Complete reference template based on Zed's One Dark containing every overridable key from Zed's upstream `ThemeStyleContent`.

---

## Installation (Local Zed)

Copy the theme into Zed's local themes directory:

```bash
mkdir -p ~/.config/zed/themes
cp -f zed-theme/archon-grid.json ~/.config/zed/themes/archon-grid.json
```

Then in Zed:
1. Open the command palette (`Ctrl+Shift+P`) and run **`theme selector: toggle`**.
2. Select **`Archon Grid`**.

> **Updating the theme later:** Zed does not always hot-reload edits to files inside `~/.config/zed/themes/` (especially through symlinks on Linux because `inotify` watches the directory rather than the symlink target). After editing `archon-grid.json`, re-run the `cp -f` command above and **fully quit and reopen Zed** if the old colors remain cached.

---

## Recommended `settings.json` Tweaks

Add these to `~/.config/zed/settings.json` to match the Archon Grid look as closely as Zed allows:

```json
{
  "theme": "Archon Grid",
  "rounded_selection": false,
  "buffer_font_family": "Space Mono",
  "ui_font_family": "Space Mono"
}
```

### Note on Squared vs. Rounded Borders
Zed's GPUI engine hardcodes `border_radius` for UI containers and does not currently expose corner-radius tokens in theme JSON files:
- Setting `"rounded_selection": false` in `settings.json` squares off editor text selections.
- Inside `archon-grid.json`, `border.variant` (`#24bd5c40`) and `editor.subheader.background` (`#23232dff`) are tuned so inner cards (such as Uncommitted Changes file headers) render as subtle flat dividers instead of high-contrast rounded boxes.

---

## Previewing & Editing in the Zed Theme Builder

You can visually inspect and tweak `archon-grid.json` at [zed.dev/theme-builder](https://zed.dev/theme-builder):

1. Open [zed.dev/theme-builder](https://zed.dev/theme-builder) and import `zed-theme/archon-grid.json`.
2. Right-click any UI or code element in the live preview to use the **Inspector** and see the exact theme token controlling it.
3. **Re-importing updates:** The browser Theme Builder stores imported themes in browser storage and does not watch local files. If you re-import an updated `archon-grid.json` with the same theme name (`"Archon Grid"`), delete/clear the previous entry (or refresh/open a clean tab) before importing so the preview doesn't stay on the cached copy.

---

## Quick Troubleshooting / Live Tweaks

If you want to test individual color changes in real time without restarting Zed, use `theme_overrides` in `~/.config/zed/settings.json` (which hot-reloads on save):

```json
{
  "theme": "Archon Grid",
  "theme_overrides": {
    "Archon Grid": {
      "border.variant": "#24bd5c40",
      "tab.active_background": "#23232dff"
    }
  }
}
```

Once satisfied, copy those values back into `zed-theme/archon-grid.json` and copy the file to `~/.config/zed/themes/archon-grid.json`.

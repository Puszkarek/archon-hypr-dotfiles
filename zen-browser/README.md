# Zen Browser Archon Grid

The theme uses the same UI palette as the Archon Grid VS Code theme in `vscode-theme/themes/color-theme.json`:

- Main background: `#23232d`
- Elevated surfaces (popups, panels, URL bar, compact floating sidebar): `#1c1c24`
- Foreground and borders: `#24bd5c`
- Hover background: `#24bd5c34`
- Active / selected accent: `#ffa96b` (`#ffa96b34` fill)
- Secondary / unloaded / muted labels: `#36d6c3`
- Links: `#5494fc`

## Files

- `userChrome.css` — Themes Zen Browser's UI chrome (compact mode floating sidebar/toolbar, vertical tabs, essentials, pinned tabs, folders, workspaces, floating URL bar/omnibox, split view, glance, menus, panels, dialogs, toasts, findbar, and media controls) with square corners and `#24bd5c` borders.
- `userContent.css` — Strictly scoped via `@-moz-document` so external websites are never modified. Themes DevTools (`chrome://devtools/`, `about:devtools-toolbox`) and internal `about:` pages (`about:preferences`, `about:config`, `about:addons`, `about:newtab`, `about:blank`, `about:zen`).
- `apply-theme.sh` — Symlinks both stylesheets into your Zen Browser profile's `chrome/` directory (backing up any existing non-symlink files to `*.bak`).

## Apply the theme

### Option A: Automated script (recommended)

1. From the repository root, run:

   ```bash
   ./zen-browser/apply-theme.sh --enable-pref
   ```

   This auto-detects your active default profile from `~/.config/zen/profiles.ini`, symlinks `userChrome.css` and `userContent.css` into `<profile>/chrome/`, and writes `toolkit.legacyUserProfileCustomizations.stylesheets = true` to `<profile>/user.js`.

2. Restart Zen Browser.

Useful script flags:

```bash
# Preview changes without modifying anything
./zen-browser/apply-theme.sh --dry-run --enable-pref

# Symlink only (if you prefer toggling the pref manually in about:config)
./zen-browser/apply-theme.sh

# Target a specific profile folder name or path
./zen-browser/apply-theme.sh --profile 'lq3745qj.Default (release)-1' --enable-pref

# Apply to every profile listed in profiles.ini
./zen-browser/apply-theme.sh --all --enable-pref
```

### Option B: Manual setup

1. Open `about:support` in Zen Browser and locate **Profile Directory**.
2. Create the `chrome/` folder inside your profile directory if it does not exist, then symlink both CSS files:

   ```bash
   mkdir -p "<profile-dir>/chrome"
   ln -sf ~/grimoire/desires/archon-hypr-dotfiles/zen-browser/userChrome.css "<profile-dir>/chrome/userChrome.css"
   ln -sf ~/grimoire/desires/archon-hypr-dotfiles/zen-browser/userContent.css "<profile-dir>/chrome/userContent.css"
   ```

3. Open `about:config`, accept the warning, search for `toolkit.legacyUserProfileCustomizations.stylesheets`, and set it to `true`.
4. Restart Zen Browser.

## Updating the theme

Because `userChrome.css` and `userContent.css` are symlinked directly to this repository, pulling updates or editing the CSS files takes effect as soon as you restart Zen Browser — no re-running the script is needed.

## Uninstall

Remove the symlinks (and restore any `*.bak` backups if present):

```bash
./zen-browser/apply-theme.sh --uninstall
```

If you used `--enable-pref`, you can also remove the `toolkit.legacyUserProfileCustomizations.stylesheets` line from `<profile>/user.js` and reset the pref in `about:config`, then restart Zen Browser.

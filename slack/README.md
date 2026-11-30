# Slack Archon Grid

The theme uses the same UI colors as the Archon Grid VS Code theme in `vscode-theme/themes/color-theme.json`:

- Main background: `#23232d`
- Raised surfaces: `#1c1c24`
- Foreground and borders: `#24bd5c`
- Hover accent: `#ffa96b`
- Links: `#5494fc`

`archon-grid.css` is embedded into Slack's Electron preload and applied at document start. No WebSocket listener or separate runtime process is used.

The overrides target Slack's component selectors (including the sidebar section headings, active channel rows, tab-rail buttons, menus, tooltips, and emoji). Slack's `.c-popover` is a full-screen positioning layer, so the theme deliberately styles the tooltip bubble and menu themselves instead of painting that wrapper.

## Apply or update the theme

1. Quit Slack completely.
2. From the repository root, run:

   ```bash
   ./slack/apply-theme.py
   ```

3. Approve the secure sudo prompt if requested, then restart Slack.

The updater uses Python's standard library only. It does not install Node packages, `asar`, or other tools. It updates `/usr/lib/slack/resources/app.asar`, validates the patched archive, and prints the path to a timestamped backup before replacing Slack's bundle.

After Slack updates replace `app.asar`, quit Slack and run the same command again. The updater replaces its previous CSS injection when present and stops without changing files if Slack's preload hook is not recognized.

## Restore a backup

Quit Slack, then use the backup path printed by the updater:

```bash
sudo -A cp --preserve=mode,timestamps \
  /usr/lib/slack/resources/app.asar.archon-grid-YYYYMMDD-HHMMSS-ffffff.bak \
  /usr/lib/slack/resources/app.asar
```

Replace the example timestamp with the actual backup filename.

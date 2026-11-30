#!/usr/bin/env python3
"""Restyle the Claude Code VS Code chat webview to match Archon Grid.

- square corners everywhere
- input focus ring uses the theme accent instead of Claude orange, no glow

The webview is an iframe, so the workbench custom CSS can't reach it; this
appends an override block to the extension's webview/index.css. Claude Code
updates replace that file, so re-run this after each update and reload VS Code.
It is idempotent (the block is replaced, not duplicated).

Usage: patch-claude-code-webview-css.py [extensions_dir]   (default: ~/.vscode/extensions)
"""

import re
import sys
from pathlib import Path

ext_root = Path(sys.argv[1] if len(sys.argv) > 1 else Path.home() / ".vscode/extensions")

BEGIN = "/* >>> archon-grid overrides >>> */"
END = "/* <<< archon-grid overrides <<< */"

# Theme accent (orange) — tab.activeForeground in Archon Grid is #ffa96b.
OVERRIDES = f"""{BEGIN}
*, *::before, *::after {{ border-radius: 0 !important; }}
:root, body {{
  --corner-radius-small: 0px; --corner-radius-medium: 0px; --corner-radius-large: 0px;
  --pill-radius: 0px; --app-list-border-radius: 0px;
  /* Claude brand colors -> theme accent */
  --app-claude-orange: var(--vscode-tab-activeForeground, #ffa96b);
  --app-claude-clay-button-orange: var(--vscode-tab-activeForeground, #ffa96b);
}}
/* Auto mode normally paints the send button red (error color); use the accent.
   bypassPermissions keeps its red warning on purpose. */
[class*="sendButton_"][data-permission-mode="auto"] {{
  background-color: var(--vscode-tab-activeForeground, #ffa96b) !important;
}}
/* Send/stop button: dark icon on the accent, like the theme's buttons */
[class*="sendButton_"][data-permission-mode="auto"] [class*="sendIcon_"],
[class*="sendButton_"][data-permission-mode="auto"] [class*="stopIcon_"],
[class*="sendButton_"]:not([data-permission-mode]) [class*="sendIcon_"],
[class*="sendButton_"]:not([data-permission-mode]) [class*="stopIcon_"],
[class*="sendButton_"][data-permission-mode="default"] [class*="sendIcon_"],
[class*="sendButton_"][data-permission-mode="default"] [class*="stopIcon_"] {{
  color: var(--vscode-button-foreground, #23232d) !important;
}}
[class*="inputContainer_"]:focus-within {{
  --focus-ring-color: var(--vscode-tab-activeForeground, #ffa96b) !important;
  border-color: var(--vscode-tab-activeForeground, #ffa96b) !important;
  box-shadow: none !important;
}}
{END}
"""


def version_key(p: Path):
    m = re.search(r"claude-code-(\d+(?:\.\d+)*)", p.name)
    return tuple(int(x) for x in m.group(1).split(".")) if m else ()


dirs = sorted(ext_root.glob("anthropic.claude-code-*"), key=version_key)
if not dirs:
    sys.exit(f"no Claude Code extension found in {ext_root}")

css = dirs[-1] / "webview" / "index.css"
text = css.read_text(encoding="utf-8")
text = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END) + r"\n?", "", text, flags=re.S)
css.write_text(text.rstrip("\n") + "\n" + OVERRIDES, encoding="utf-8")
print(f"patched {css} — run 'Developer: Reload Window'")

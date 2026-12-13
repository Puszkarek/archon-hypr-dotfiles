#!/usr/bin/env python3
"""Re-apply the Archon Grid VS Code customizations after an update.

Run it after a VS Code update or a Claude Code extension update. It does:

1. Ownership: VS Code updates put /usr/share/code back under root, so the
   Custom CSS and JS Loader extension can't write workbench.html anymore.
   This chowns it back to you (asks for sudo only when needed).
2. Claude Code webview: the chat webview is an iframe the workbench custom CSS
   can't reach, so an override block is appended to the extension's
   webview/index.css (square corners, theme accent instead of Claude orange).
   Idempotent: the block is replaced, not duplicated.
3. Custom CSS: waits for you to run "Enable Custom CSS and JS" in VS Code
   (it's a VS Code command, it can't be run from here), then checks
   workbench.html really got patched.
4. Checksums: rewrites the checksums in product.json to match the patched
   files so VS Code stops saying the installation is corrupt.

Then fully restart VS Code (close every window, a window reload isn't enough).

Usage: vscode-reapply-customizations.py [--app-dir DIR] [--extensions-dir DIR] [--no-wait]
  --app-dir         default: /usr/share/code/resources/app
  --extensions-dir  default: ~/.vscode/extensions
  --no-wait         skip step 3 (only re-patch the webview and checksums)
"""

import argparse
import base64
import getpass
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

parser = argparse.ArgumentParser(description="Re-apply Archon Grid VS Code customizations")
parser.add_argument("--app-dir", default="/usr/share/code/resources/app")
parser.add_argument("--extensions-dir", default=str(Path.home() / ".vscode/extensions"))
parser.add_argument("--no-wait", action="store_true")
args = parser.parse_args()

app = Path(args.app_dir)
ext_root = Path(args.extensions_dir)
code_root = app.parents[1]  # /usr/share/code
workbench_html = app / "out/vs/code/electron-browser/workbench/workbench.html"


def step(msg: str):
    print(f"\n==> {msg}")


# 1. Ownership ----------------------------------------------------------------

def fix_ownership():
    step(f"ownership of {code_root}")
    uid = os.getuid()
    not_mine = any(
        p.stat().st_uid != uid
        for p in [workbench_html, workbench_html.parent, app / "product.json"]
    )
    if not not_mine:
        print("already owned by you")
        return
    user = getpass.getuser()
    print(f"files are owned by root after the update, running: sudo chown -R {user} {code_root}")
    subprocess.run(["sudo", "chown", "-R", user, str(code_root)], check=True)


# 2. Claude Code webview ------------------------------------------------------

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


def patch_claude_webview():
    step("Claude Code webview css")
    dirs = sorted(ext_root.glob("anthropic.claude-code-*"), key=version_key)
    if not dirs:
        print(f"skip: no Claude Code extension found in {ext_root}")
        return
    css = dirs[-1] / "webview" / "index.css"
    text = css.read_text(encoding="utf-8")
    text = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END) + r"\n?", "", text, flags=re.S)
    css.write_text(text.rstrip("\n") + "\n" + OVERRIDES, encoding="utf-8")
    print(f"patched {css}")


# 3. Custom CSS ---------------------------------------------------------------

MARKER = "<!-- !! VSCODE-CUSTOM-CSS-START !! -->"


def custom_css_applied() -> bool:
    return MARKER in workbench_html.read_text(encoding="utf-8")


def wait_for_custom_css():
    step("custom css in workbench.html")
    while not custom_css_applied():
        print('not applied. In VS Code run "Enable Custom CSS and JS" from the command palette')
        print("(if it says it's already enabled, run \"Reload Custom CSS and JS\")")
        print("ignore its restart prompt for now")
        try:
            input("press Enter when done (Ctrl+C to stop) ")
        except (KeyboardInterrupt, EOFError):
            sys.exit("\nstopped, checksums not fixed")
    print("applied")


# 4. Checksums ----------------------------------------------------------------

def fix_checksums():
    step("product.json checksums")
    product_path = app / "product.json"
    out_dir = app / "out"
    product = json.loads(product_path.read_text(encoding="utf-8"))
    checksums = product.get("checksums", {})

    changed = 0
    for rel, old in checksums.items():
        file = out_dir / rel
        if not file.exists():
            print(f"skip (missing): {rel}")
            continue
        new = base64.b64encode(hashlib.sha256(file.read_bytes()).digest()).decode().rstrip("=")
        if new != old:
            checksums[rel] = new
            changed += 1
            print(f"updated: {rel}")

    if not changed:
        print("checksums already match")
        return

    # Keep a backup of the pristine product.json of this VS Code version.
    backup = product_path.with_suffix(".json.bak-checksums")
    shutil.copy2(product_path, backup)
    product_path.write_text(json.dumps(product, indent="\t") + "\n", encoding="utf-8")
    print(f"{changed} checksum(s) fixed")


fix_ownership()
patch_claude_webview()
if not args.no_wait:
    wait_for_custom_css()
fix_checksums()
print("\ndone, now fully restart VS Code (close every window)")

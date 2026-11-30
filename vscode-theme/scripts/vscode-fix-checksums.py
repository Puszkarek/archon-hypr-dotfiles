#!/usr/bin/env python3
"""Recompute VS Code's file checksums in product.json.

The Custom CSS and JS Loader extension patches VS Code's workbench files, which
makes VS Code warn "Your Code installation appears to be corrupt". This rewrites
the checksums to match the patched files so the warning goes away.

Run it after every "Enable/Reload Custom CSS and JS" and after VS Code updates
(once the custom CSS has been re-applied). Restart VS Code afterwards.

Usage: vscode-fix-checksums.py [app_dir]   (default: /usr/share/code/resources/app)
"""

import base64
import hashlib
import json
import shutil
import sys
from pathlib import Path

app = Path(sys.argv[1] if len(sys.argv) > 1 else "/usr/share/code/resources/app")
product_path = app / "product.json"
out_dir = app / "out"

text = product_path.read_text(encoding="utf-8")
product = json.loads(text)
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
    print("checksums already match, nothing to do")
    sys.exit(0)

backup = product_path.with_suffix(".json.bak-checksums")
if not backup.exists():
    shutil.copy2(product_path, backup)

product_path.write_text(json.dumps(product, indent="\t") + "\n", encoding="utf-8")
print(f"{changed} checksum(s) fixed — restart VS Code")

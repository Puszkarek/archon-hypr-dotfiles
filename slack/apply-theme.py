#!/usr/bin/env python3
"""Inject archon-grid.css into Slack's Electron app.asar without extra packages."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any


ASAR_PATH = Path(
    os.environ.get("SLACK_ASAR", "/usr/lib/slack/resources/app.asar")
).resolve()
THEME_PATH = Path(__file__).with_name("archon-grid.css")
PRELOAD_PATH = ("dist", "preload.bundle.js")
HOOK = b'process.on("document-start",()=>{!window.opener'
INJECT_PREFIX = b'process.on("document-start",()=>{B.webFrame.insertCSS('
INJECT_SUFFIX = (
    b').catch(e=>console.error("Archon Grid CSS injection failed",e));!window.opener'
)
BLOCK_SIZE = 4 * 1024 * 1024


def fail(message: str) -> None:
    raise SystemExit(message)


def needs_root(asar_path: Path) -> bool:
    if os.geteuid() == 0:
        return False
    return not (os.access(asar_path, os.W_OK) and os.access(asar_path.parent, os.W_OK))


def run_as_root() -> None:
    if os.geteuid() == 0:
        return
    sudo = shutil.which("sudo")
    if sudo is None:
        fail("sudo is required to update Slack; no files were changed.")
    result = subprocess.run(
        [sudo, "-A", sys.executable, str(Path(__file__).resolve()), *sys.argv[1:]],
        check=False,
    )
    raise SystemExit(result.returncode)


def slack_is_running() -> bool:
    proc = Path("/proc")
    if not proc.is_dir():
        return False
    for entry in proc.iterdir():
        if not entry.name.isdigit() or int(entry.name) == os.getpid():
            continue
        try:
            name = (entry / "comm").read_text(encoding="utf-8").strip().lower()
        except (FileNotFoundError, PermissionError, ProcessLookupError):
            continue
        if name in {"slack", "slack-desktop"}:
            return True
    return False


def read_asar(data: bytes) -> tuple[dict[str, Any], bytes]:
    if len(data) < 16:
        fail("The Slack archive is too small to be a valid ASAR.")

    outer_pickle_size, header_size = struct.unpack_from("<II", data, 0)
    if outer_pickle_size != 4 or 8 + header_size > len(data):
        fail("Unrecognized ASAR header; Slack's archive was not changed.")

    inner_pickle_size, json_size = struct.unpack_from("<II", data, 8)
    padded_json_size = (json_size + 3) & ~3
    if inner_pickle_size != header_size - 4 or 8 + padded_json_size != header_size:
        fail("Invalid ASAR header lengths; Slack's archive was not changed.")

    header_start = 16
    header_end = header_start + json_size
    try:
        header = json.loads(data[header_start:header_end])
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        fail(f"Could not parse Slack's ASAR header: {error}")
    return header, data[8 + header_size :]


def asar_bytes(header: dict[str, Any], payload: bytes) -> bytes:
    header_json = json.dumps(
        header, ensure_ascii=False, separators=(",", ":")
    ).encode("utf-8")
    padded_json = header_json + b"\0" * ((-len(header_json)) % 4)
    inner_pickle = (
        struct.pack("<II", 4 + len(padded_json), len(header_json)) + padded_json
    )
    return struct.pack("<II", 4, len(inner_pickle)) + inner_pickle + payload


def preload_entry(header: dict[str, Any]) -> dict[str, Any]:
    entry: Any = header.get("files", {})
    for name in PRELOAD_PATH:
        entry = entry.get(name, {})
        if not isinstance(entry, dict):
            fail("Slack's preload bundle is missing; no files were changed.")
        if name != PRELOAD_PATH[-1]:
            entry = entry.get("files", {})
    if "offset" not in entry or "size" not in entry or entry.get("unpacked"):
        fail("Slack's preload bundle is not a packed ASAR file.")
    return entry


def strip_previous_hook(preload: bytes) -> bytes:
    if preload.count(HOOK) == 1:
        return preload

    if preload.count(INJECT_PREFIX) != 1:
        fail(
            "Could not identify Slack's document-start hook exactly once. "
            "This Slack version may have changed; no files were changed."
        )
    start = preload.index(INJECT_PREFIX)
    end = preload.find(INJECT_SUFFIX, start + len(INJECT_PREFIX))
    if end < 0:
        fail(
            "Found the theme hook but could not find its end. "
            "No files were changed."
        )
    end += len(INJECT_SUFFIX)
    cleaned = preload[:start] + HOOK + preload[end:]
    if cleaned.count(HOOK) != 1:
        fail("Could not restore a unique preload hook; no files were changed.")
    return cleaned


def make_integrity(data: bytes) -> dict[str, Any]:
    blocks = [
        hashlib.sha256(data[i : i + BLOCK_SIZE]).hexdigest()
        for i in range(0, len(data), BLOCK_SIZE)
    ]
    return {
        "algorithm": "SHA256",
        "hash": hashlib.sha256(data).hexdigest(),
        "blockSize": BLOCK_SIZE,
        "blocks": blocks,
    }


def check_javascript(preload: bytes) -> None:
    node = shutil.which("node")
    if node is None:
        print("Node.js is unavailable; skipped optional preload syntax check.")
        return
    with tempfile.NamedTemporaryFile(suffix=".js") as check_file:
        check_file.write(preload)
        check_file.flush()
        result = subprocess.run(
            [node, "--check", check_file.name],
            check=False,
            capture_output=True,
            text=True,
        )
    if result.returncode:
        fail(f"Patched preload failed Node.js syntax check:\n{result.stderr}")


def verify_archive(data: bytes, css_literal: bytes) -> None:
    header, payload = read_asar(data)
    entry = preload_entry(header)
    offset = int(entry["offset"])
    size = int(entry["size"])
    preload = payload[offset : offset + size]
    if len(preload) != size or css_literal not in preload:
        fail("The staged archive did not retain the injected theme.")
    if entry.get("integrity") != make_integrity(preload):
        fail("The staged preload integrity data does not match.")


def main() -> None:
    if slack_is_running():
        fail("Quit Slack completely, then run this updater again.")
    if not ASAR_PATH.is_file():
        fail(f"Slack archive not found: {ASAR_PATH}")
    if not THEME_PATH.is_file():
        fail(f"Theme file not found: {THEME_PATH}")
    if needs_root(ASAR_PATH):
        run_as_root()

    original_stat = ASAR_PATH.stat()
    original = ASAR_PATH.read_bytes()
    header, payload = read_asar(original)
    entry = preload_entry(header)
    offset = int(entry["offset"])
    size = int(entry["size"])
    preload = payload[offset : offset + size]
    if len(preload) != size:
        fail("Slack's preload bundle is truncated; no files were changed.")

    preload = strip_previous_hook(preload)
    css = THEME_PATH.read_text(encoding="utf-8")
    css_literal = json.dumps(css, ensure_ascii=False, separators=(",", ":"))
    if json.loads(css_literal) != css:
        fail("Could not encode the theme for the preload bundle.")
    injection = (
        INJECT_PREFIX
        + css_literal.encode("utf-8")
        + INJECT_SUFFIX
    )
    if preload.count(HOOK) != 1:
        fail("Slack's document-start hook is not unique; no files were changed.")
    patched_preload = preload.replace(HOOK, injection, 1)
    check_javascript(patched_preload)

    if offset + size == len(payload):
        new_offset = offset
        new_payload = payload[:offset] + patched_preload
    else:
        new_offset = len(payload)
        new_payload = payload + patched_preload

    entry["offset"] = str(new_offset)
    entry["size"] = len(patched_preload)
    entry["integrity"] = make_integrity(patched_preload)
    updated = asar_bytes(header, new_payload)
    verify_archive(updated, css_literal.encode("utf-8"))

    backup_path = ASAR_PATH.with_name(
        f"{ASAR_PATH.name}.archon-grid-{datetime.now():%Y%m%d-%H%M%S-%f}.bak"
    )
    if backup_path.exists():
        fail(f"Backup already exists: {backup_path}; no files were changed.")

    fd, temporary_name = tempfile.mkstemp(
        prefix=f".{ASAR_PATH.name}.archon-grid-",
        dir=ASAR_PATH.parent,
    )
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(fd, "wb") as staged:
            staged.write(updated)
            staged.flush()
            os.fsync(staged.fileno())
            if os.geteuid() == 0:
                os.fchown(staged.fileno(), original_stat.st_uid, original_stat.st_gid)
            os.fchmod(staged.fileno(), stat.S_IMODE(original_stat.st_mode))
        verify_archive(temporary_path.read_bytes(), css_literal.encode("utf-8"))
        shutil.copy2(ASAR_PATH, backup_path)
        os.replace(temporary_path, ASAR_PATH)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()

    print(f"Applied Archon Grid to {ASAR_PATH}")
    print(f"Backup: {backup_path}")
    print("Restart Slack to load the updated theme.")


if __name__ == "__main__":
    main()

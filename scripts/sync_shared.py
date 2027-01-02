#!/usr/bin/env python3
"""Sync canonical shared scripts and reference guides across self-contained skills.

Each skill stays standalone for `npx skills add`; edit only the canonical source
files listed below and run this script to propagate updates (or `--check` in CI).
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# Canonical 源 -> 需要保持字节级一致的目标副本路径
SYNC_MAP: dict[str, tuple[str, ...]] = {
    "skills/i-want/scripts/spec_state.py": (
        "skills/plan-it/scripts/spec_state.py",
        "skills/do-it/scripts/spec_state.py",
        "skills/double-check/scripts/spec_state.py",
        "skills/never-again/scripts/spec_state.py",
    ),
    "skills/plan-it/references/principles.md": (
        "skills/do-it/references/principles.md",
        "skills/double-check/references/principles.md",
    ),
    "skills/plan-it/references/craft/frontend-ui.md": (
        "skills/do-it/references/craft/frontend-ui.md",
        "skills/double-check/references/craft/frontend-ui.md",
    ),
    "skills/plan-it/references/craft/backend-api.md": (
        "skills/do-it/references/craft/backend-api.md",
        "skills/double-check/references/craft/backend-api.md",
    ),
    "skills/plan-it/references/craft/library-cli.md": (
        "skills/do-it/references/craft/library-cli.md",
        "skills/double-check/references/craft/library-cli.md",
    ),
}


def sync_all(repo_root: Path, *, check_only: bool) -> int:
    drifted: list[tuple[str, str]] = []
    updated = 0

    for src_rel, targets in SYNC_MAP.items():
        src = repo_root / src_rel
        if not src.is_file():
            print(f"[ERROR] Missing canonical source: {src_rel}", file=sys.stderr)
            return 1
        src_bytes = src.read_bytes()

        for dst_rel in targets:
            dst = repo_root / dst_rel
            if dst.is_file() and dst.read_bytes() == src_bytes:
                continue
            drifted.append((src_rel, dst_rel))
            if not check_only:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
                updated += 1

    if check_only:
        if drifted:
            print("Shared skill files are out of sync:", file=sys.stderr)
            for src_rel, dst_rel in drifted:
                print(f"  - {dst_rel} (differs from {src_rel})", file=sys.stderr)
            print("Run `python3 scripts/sync_shared.py` to synchronize.", file=sys.stderr)
            return 1
        print("OK: all shared scripts and guides are in sync.")
        return 0

    if updated == 0:
        print("Already in sync (0 files updated).")
    else:
        print(f"Synced {updated} file(s):")
        for _, dst_rel in drifted:
            print(f"  - {dst_rel}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sync shared cc-skills files from canonical sources")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify byte-identical copies without modifying files (non-zero on drift)",
    )
    args = parser.parse_args(argv)
    return sync_all(REPO_ROOT, check_only=args.check)


if __name__ == "__main__":
    sys.exit(main())

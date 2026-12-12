"""Purge legacy weak/default credentials (SC-001).

Port of `php artisan cmt:auth:purge-weak-credentials`.

Report only by default; --delete also drops the matching users and their sessions.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from app.auth import STORE  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Find and optionally purge users with weak/default credentials (SC-001)"
    )
    ap.add_argument("--delete", action="store_true",
                    help="delete the weak accounts (default: report only)")
    args = ap.parse_args(argv)

    found = STORE.find_weak_credentials(delete=args.delete)
    if not found:
        print("No weak/default credentials found.")
        return 0

    print("ID\tUsername\tRole\tMatched Weak Password")
    for f in found:
        print(f"{f['id']}\t{f['username']}\t{f['role']}\t{f['weak_password']}")

    if args.delete:
        print(f"Deleted {len(found)} weak account(s).")
    else:
        print(f"{len(found)} weak account(s) found. Re-run with --delete to purge.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

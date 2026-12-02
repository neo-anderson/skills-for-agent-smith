#!/usr/bin/env python3
"""Inspect, complete, cancel, or delete Things 3 to-dos strictly by exact ID.

Mutating actions (complete, cancel, delete) default to a dry-run preview unless --yes is passed,
so you can show the exact items to the user for confirmation before executing.
"""

import argparse
import json
import subprocess
import sys


def as_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def run_osascript(script: str) -> str:
    res = subprocess.run(["osascript", "-"], input=script, text=True, capture_output=True)
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or f"osascript exited {res.returncode}")
    return res.stdout


def inspect_ids(ids: list[str]) -> list[dict]:
    sep = "|||FIELD|||"
    lines = ['tell application "Things3"', "\tset outList to {}"]
    for tid in ids:
        lines.append(f"""\ttry
\t\tset t to to do id {as_str(tid)}
\t\tset pName to ""
\t\ttry
\t\t\tset pName to name of project of t
\t\tend try
\t\tset end of outList to ({as_str(tid)} & {as_str(sep)} & (name of t) & {as_str(sep)} & (status of t as string) & {as_str(sep)} & pName & {as_str(sep)} & (tag names of t))
\ton error errMsg
\t\tset end of outList to ({as_str(tid)} & {as_str(sep)} & "NOT_FOUND" & {as_str(sep)} & errMsg & {as_str(sep)} & "" & {as_str(sep)} & "")
\tend try""")
    lines.append("end tell")
    lines.append("set AppleScript's text item delimiters to linefeed")
    lines.append("return outList as string")
    raw = run_osascript("\n".join(lines)).strip()
    results = []
    if not raw:
        return results
    for row in raw.split("\n"):
        parts = row.split(sep)
        if len(parts) == 5:
            results.append({
                "id": parts[0],
                "name": parts[1],
                "status": parts[2],
                "project": parts[3],
                "tags": parts[4],
            })
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Safely inspect or mutate Things 3 to-dos by ID.")
    parser.add_argument("--action", choices=["inspect", "complete", "cancel", "delete"], required=True)
    parser.add_argument("--id", dest="ids", action="append", default=[], help="To-do ID (repeatable)")
    parser.add_argument("--ids-file", help="File with one to-do ID per line")
    parser.add_argument("--yes", action="store_true", help="Required to execute complete/cancel/delete")
    args = parser.parse_args()

    ids = list(args.ids)
    if args.ids_file:
        with open(args.ids_file, "r", encoding="utf-8") as f:
            ids.extend(line.strip() for line in f if line.strip())
    # Deduplicate preserving order
    ids = list(dict.fromkeys(ids))
    if not ids:
        print("No IDs provided.", file=sys.stderr)
        return 2

    before = inspect_ids(ids)
    if args.action == "inspect" or not args.yes:
        payload = {
            "mode": "inspect" if args.action == "inspect" else f"dry_run:{args.action}",
            "count": len(before),
            "items": before,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    lines = ['tell application "Things3"']
    for tid in ids:
        if args.action == "complete":
            lines.append(f"\tset status of to do id {as_str(tid)} to completed")
        elif args.action == "cancel":
            lines.append(f"\tset status of to do id {as_str(tid)} to canceled")
        elif args.action == "delete":
            lines.append(f"\tdelete to do id {as_str(tid)}")
    lines.append("end tell")
    run_osascript("\n".join(lines))

    after = inspect_ids(ids) if args.action in ("complete", "cancel") else None
    payload = {
        "action": args.action,
        "count": len(ids),
        "before": before,
    }
    if after is not None:
        payload["after"] = after
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

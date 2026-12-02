#!/usr/bin/env python3
"""Batch-dump Things 3 to-dos by list, tag, or project using fast property-array AppleScript."""

import argparse
import json
import subprocess
import sys
from collections import Counter


def as_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def run_osascript(script: str) -> str:
    res = subprocess.run(["osascript", "-"], input=script, text=True, capture_output=True)
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or f"osascript exited {res.returncode}")
    return res.stdout


def main() -> int:
    parser = argparse.ArgumentParser(description="Batch-dump Things 3 to-dos.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--list", dest="list_name", help='Built-in list (e.g. "Today", "Inbox")')
    group.add_argument("--tag", dest="tag_name", help='Tag name (e.g. "Errands")')
    group.add_argument("--project", dest="project_name", help="Project name")
    parser.add_argument("--status", choices=["open", "completed", "canceled", "all"], default="all")
    parser.add_argument("--counts", action="store_true", help="Print value counts by task name")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args()

    if args.list_name:
        target = f'list {as_str(args.list_name)}'
    elif args.tag_name:
        target = f'tag {as_str(args.tag_name)}'
    else:
        target = f'project {as_str(args.project_name)}'

    sep = "|||SECTION|||"
    script = f"""
tell application "Things3"
\tset theNames to get name of every to do of {target}
\tset theIds to get id of every to do of {target}
\tset theStatuses to get status of every to do of {target}
\tset theCreated to get creation date of every to do of {target}
end tell
set AppleScript's text item delimiters to linefeed
return (theNames as string) & linefeed & {as_str(sep)} & linefeed & (theIds as string) & linefeed & {as_str(sep)} & linefeed & (theStatuses as string) & linefeed & {as_str(sep)} & linefeed & (theCreated as string)
"""
    raw = run_osascript(script).rstrip("\n")
    parts = raw.split(f"\n{sep}\n")
    if len(parts) != 4:
        print(f"Unexpected AppleScript output format ({len(parts)} parts)", file=sys.stderr)
        return 1

    names = parts[0].split("\n") if parts[0] else []
    ids = parts[1].split("\n") if parts[1] else []
    statuses = parts[2].split("\n") if parts[2] else []
    created = parts[3].split("\n") if parts[3] else []

    items = []
    for n, i, s, c in zip(names, ids, statuses, created):
        if args.status != "all" and s != args.status:
            continue
        items.append({"id": i, "name": n, "status": s, "created": c})

    if args.counts:
        counts = Counter(item["name"] for item in items)
        if args.json:
            print(json.dumps({"total": len(items), "counts": counts.most_common()}, ensure_ascii=False, indent=2))
        else:
            print(f"Total ({args.status}): {len(items)}")
            for name, cnt in counts.most_common():
                print(f"  {cnt:3d}  {name}")
        return 0

    if args.json:
        print(json.dumps(items, ensure_ascii=False, indent=2))
    else:
        for item in items:
            print(f"{item['id']} | {item['status']:9s} | {item['name']} | {item['created']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

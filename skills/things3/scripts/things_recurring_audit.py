#!/usr/bin/env python3
"""Safe batch audit of recurring/duplicated open tasks in Things 3 (zero repeat loops)."""

import json
import os
import subprocess
import sys
from collections import defaultdict


def run_osascript(script: str) -> str:
    res = subprocess.run(["osascript", "-"], input=script, text=True, capture_output=True)
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or f"osascript exited {res.returncode}")
    return res.stdout


def main() -> int:
    sep = "|||SECTION|||"
    script = f"""
tell application "Things3"
\tset theNames to get name of every to do
\tset theIds to get id of every to do
\tset theStatuses to get status of every to do
\tset theCreated to get creation date of every to do
\tset upcomingIds to get id of every to do of list "Upcoming"
end tell
set AppleScript's text item delimiters to linefeed
return (theNames as string) & linefeed & "{sep}" & linefeed & (theIds as string) & linefeed & "{sep}" & linefeed & (theStatuses as string) & linefeed & "{sep}" & linefeed & (theCreated as string) & linefeed & "{sep}" & linefeed & (upcomingIds as string)
"""
    raw = run_osascript(script).rstrip("\n")
    parts = raw.split(f"\n{sep}\n")
    if len(parts) != 5:
        print(f"Unexpected section count: {len(parts)}", file=sys.stderr)
        return 1

    names = parts[0].split("\n") if parts[0] else []
    ids = parts[1].split("\n") if parts[1] else []
    statuses = parts[2].split("\n") if parts[2] else []
    created = parts[3].split("\n") if parts[3] else []
    upcoming_ids = set(parts[4].split("\n") if parts[4] else [])

    by_name = defaultdict(list)
    total_open = 0
    for n, i, s, c in zip(names, ids, statuses, created):
        if s != "open":
            continue
        total_open += 1
        by_name[n].append({
            "id": i,
            "created": c,
            "in_upcoming": i in upcoming_ids,
            "midnight_created": "12:00:00" in c,
        })

    duplicated = []
    single_recurring_candidates = []
    for n, entries in by_name.items():
        if len(entries) >= 2:
            duplicated.append((len(entries), n, entries))
        else:
            e = entries[0]
            if e["in_upcoming"] or e["midnight_created"]:
                single_recurring_candidates.append((n, e))

    duplicated.sort(key=lambda x: (-x[0], x[1].lower()))
    single_recurring_candidates.sort(key=lambda x: x[0].lower())

    out_path = os.path.join(
        os.environ.get("TMPDIR", "/tmp"),
        "things_recurring_audit.json",
    )
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "total_open": total_open,
                "duplicated": [
                    {"name": n, "count": cnt, "entries": entries}
                    for cnt, n, entries in duplicated
                ],
                "single_upcoming_or_midnight": [
                    {"name": n, **e} for n, e in single_recurring_candidates
                ],
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    print(f"Total open tasks: {total_open}")
    print(f"Duplicated titles (count >= 2): {len(duplicated)} titles ({sum(c for c, _, _ in duplicated)} items)")
    print("\n=== DUPLICATED OPEN TASKS ===")
    for cnt, n, entries in duplicated:
        up_cnt = sum(1 for e in entries if e["in_upcoming"])
        tag = f" [Upcoming:{up_cnt}]" if up_cnt else ""
        print(f"  {cnt:3d}  {n}{tag}")

    print(f"\n=== SINGLE-COPY IN UPCOMING / MIDNIGHT-SPAWNED ({len(single_recurring_candidates)}) ===")
    for n, e in single_recurring_candidates:
        flags = []
        if e["in_upcoming"]:
            flags.append("Upcoming")
        if e["midnight_created"]:
            flags.append("12:00AM")
        print(f"  [{', '.join(flags)}] {n}")

    print(f"\nFull IDs saved to: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

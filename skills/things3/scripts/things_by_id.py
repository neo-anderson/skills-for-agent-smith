#!/usr/bin/env python3
"""Inspect, complete, cancel, or delete Things 3 to-dos strictly by exact ID.

inspect returns full metadata for each to-do: id, name, status, project, area,
tags, notes, and all dates (due/start/completion/creation/modification/cancellation).

Mutating actions (complete, cancel, delete) default to a dry-run preview unless --yes is passed,
so you can show the exact items to the user for confirmation before executing.
"""

import argparse
import json
import subprocess
import sys

SEP = "|||FIELD|||"
FIELDS = ["id", "name", "status", "project", "area", "tags", "notes",
          "due date", "activation date", "completion date", "creation date",
          "modification date", "cancellation date"]
# NOTE: Things has no "start date" property — the UI's start date (Upcoming
# scheduling) is scriptable as "activation date" (schedule's cocoa key).
DATE_PROPS = ["due date", "activation date", "completion date",
              "creation date", "modification date", "cancellation date"]

# AppleScript handlers: esc() escapes backslash/CR/LF/tab so multi-line notes
# survive the linefeed-delimited transport; fmtDate() renders dates as ISO-like
# strings ("YYYY-MM-DD HH:MM:SS") or "" when unset.
HANDLERS = r'''
on esc(s)
	set bs to character id 92
	set AppleScript's text item delimiters to bs
	set ps to text items of s
	set AppleScript's text item delimiters to (bs & bs)
	set s to ps as string
	set AppleScript's text item delimiters to return
	set ps to text items of s
	set AppleScript's text item delimiters to "\\r"
	set s to ps as string
	set AppleScript's text item delimiters to linefeed
	set ps to text items of s
	set AppleScript's text item delimiters to "\\n"
	set s to ps as string
	set AppleScript's text item delimiters to tab
	set ps to text items of s
	set AppleScript's text item delimiters to "\\t"
	set s to ps as string
	set AppleScript's text item delimiters to ""
	return s
end esc

on pad2(n)
	set s to n as string
	if the length of s < 2 then set s to "0" & s
	return s
end pad2

on fmtDate(d)
	if d is missing value then return ""
	try
		return (year of d as string) & "-" & my pad2(month of d as integer) & "-" & my pad2(day of d) & " " & my pad2(hours of d) & ":" & my pad2(minutes of d) & ":" & my pad2(seconds of d)
	on error
		return ""
	end try
end fmtDate
'''


def as_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def run_osascript(script: str) -> str:
    res = subprocess.run(["osascript", "-"], input=script, text=True, capture_output=True)
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or f"osascript exited {res.returncode}")
    return res.stdout


def id_block(tid: str) -> str:
    q = as_str(tid)
    sep_q = as_str(SEP)
    lines = [
        "\ttry",
        f"\t\tset t to to do id {q}",
        "\t\tset rec to {}",
        f"\t\tset end of rec to {q}",
        "\t\tset end of rec to (name of t)",
        "\t\tset end of rec to (status of t as string)",
        '\t\tset pName to ""',
        "\t\ttry",
        "\t\t\tset pName to name of project of t",
        "\t\tend try",
        "\t\tset end of rec to pName",
        '\t\tset aName to ""',
        "\t\ttry",
        "\t\t\tset aName to name of area of t",
        "\t\tend try",
        "\t\tset end of rec to aName",
        "\t\tset end of rec to (tag names of t)",
        "\t\tset end of rec to my esc(notes of t)",
    ]
    for i, prop in enumerate(DATE_PROPS, start=1):
        lines += [
            f'\t\tset d{i} to ""',
            "\t\ttry",
            f"\t\t\tset d{i} to my fmtDate({prop} of t)",
            "\t\tend try",
            f"\t\tset end of rec to d{i}",
        ]
    lines += [
        f"\t\tset AppleScript's text item delimiters to {sep_q}",
        "\t\tset end of outList to (rec as string)",
        "\t\tset AppleScript's text item delimiters to \"\"",
        "\ton error errMsg",
        # NOT_FOUND row built as a list (delimiters only apply to list coercion):
        # id, name, status, project, area, tags, notes(err), 6 dates
        "\t\tset errRec to {}",
        f"\t\tset end of errRec to {q}",
        "\t\tset end of errRec to \"NOT_FOUND\"",
        "\t\tset end of errRec to \"\"",
        "\t\tset end of errRec to \"\"",
        "\t\tset end of errRec to \"\"",
        "\t\tset end of errRec to \"\"",
        "\t\tset end of errRec to my esc(errMsg)",
        "\t\tset end of errRec to \"\"",
        "\t\tset end of errRec to \"\"",
        "\t\tset end of errRec to \"\"",
        "\t\tset end of errRec to \"\"",
        "\t\tset end of errRec to \"\"",
        "\t\tset end of errRec to \"\"",
        f"\t\tset AppleScript's text item delimiters to {sep_q}",
        "\t\tset end of outList to (errRec as string)",
        "\t\tset AppleScript's text item delimiters to \"\"",
        "\tend try",
    ]
    return "\n".join(lines)


def unescape_field(s: str) -> str:
    out = []
    i = 0
    while i < len(s):
        c = s[i]
        if c == "\\" and i + 1 < len(s):
            nxt = s[i + 1]
            if nxt in "nrt\\":
                out.append({"n": "\n", "r": "\r", "t": "\t", "\\": "\\"}[nxt])
                i += 2
                continue
        out.append(c)
        i += 1
    return "".join(out)


def inspect_ids(ids: list[str]) -> list[dict]:
    lines = ['tell application "Things3"', "\tset outList to {}"]
    for tid in ids:
        lines.append(id_block(tid))
    lines.append("end tell")
    lines.append("set AppleScript's text item delimiters to linefeed")
    lines.append("return outList as string")
    script = HANDLERS + "\n" + "\n".join(lines) + "\n"
    raw = run_osascript(script).strip()
    results = []
    if not raw:
        return results
    for row in raw.split("\n"):
        parts = row.split(SEP)
        if len(parts) != len(FIELDS):
            continue
        rec = dict(zip(FIELDS, parts))
        if rec["name"] == "NOT_FOUND":
            rec["error"] = unescape_field(rec["notes"])
            rec["notes"] = ""
        else:
            rec["notes"] = unescape_field(rec["notes"])
        results.append(rec)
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
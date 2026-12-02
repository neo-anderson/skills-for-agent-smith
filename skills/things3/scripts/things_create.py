#!/usr/bin/env python3
"""Create a Things 3 to-do, assign project/tags/notes, and verify placement."""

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


def main() -> int:
    parser = argparse.ArgumentParser(description="Create and verify a Things 3 to-do.")
    parser.add_argument("--name", required=True, help="To-do title")
    parser.add_argument("--project", help="Exact project name (assigned explicitly after creation)")
    parser.add_argument("--tags", help="Comma-separated existing tag names")
    parser.add_argument("--notes", help="Notes text")
    args = parser.parse_args()

    props = [f"name:{as_str(args.name)}"]
    if args.tags:
        props.append(f"tag names:{as_str(args.tags)}")
    if args.notes:
        props.append(f"notes:{as_str(args.notes)}")

    assign_project = ""
    if args.project:
        assign_project = f"\tset project of newToDo to project {as_str(args.project)}\n"

    script = f"""
tell application "Things3"
\tset newToDo to make new to do with properties {{{", ".join(props)}}}
{assign_project}\tset todoId to id of newToDo
\tset todoName to name of newToDo
\tset todoTags to tag names of newToDo
\tset todoProj to ""
\ttry
\t\tset todoProj to name of project of newToDo
\tend try
\treturn todoId & linefeed & todoName & linefeed & todoProj & linefeed & todoTags
end tell
"""
    out = run_osascript(script).rstrip("\n").split("\n")
    result = {
        "id": out[0] if len(out) > 0 else "",
        "name": out[1] if len(out) > 1 else "",
        "project": out[2] if len(out) > 2 else "",
        "tags": out[3] if len(out) > 3 else "",
    }
    if args.project and result["project"] != args.project:
        print(f"Verification failed: expected project {args.project!r}, got {result['project']!r}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

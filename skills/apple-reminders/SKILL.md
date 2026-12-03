---
name: apple-reminders
description: "Apple Reminders via remindctl: add, list, complete, edit."
version: 1.0.0
author: neo-anderson
license: MIT
platforms: [macos]
prerequisites:
  commands: [remindctl]
metadata:
  hermes:
    tags: [Reminders, tasks, todo, macOS, Apple]
    related_skills: [things3]
  openclaw:
    emoji: "\U0001F4CB"
    requires:
      bins: [remindctl]
      os: [darwin]
---
# Apple Reminders (remindctl)

Manage Apple Reminders from the terminal with `remindctl`. Tasks sync across Apple devices via iCloud.

Originally based on the `apple-reminders` skill bundled with Hermes — this copy adds non-local-timezone handling and a bulk-audit/overdue-scan pattern.

## Prerequisites

- **macOS** with Reminders.app
- Install: `brew install steipete/tap/remindctl`
- Grant Reminders permission when prompted
- Check: `remindctl status` / Request: `remindctl authorize`

## When to Use

- User mentions "reminder" or "Reminders app"
- Creating personal to-dos with due dates that sync to iOS
- Managing Apple Reminders lists

## When NOT to Use

- Calendar events → use Apple Calendar / Google Calendar
- Project task management → GitHub Issues, Notion, etc.
- Scheduling agent alerts → agent cron/alert tool

## Quick Reference

```bash
remindctl                    # Today's reminders
remindctl today              # Today
remindctl overdue            # Past due
remindctl all                # Everything
remindctl 2026-01-04         # Specific date
```

### Create

```bash
remindctl add "Buy milk"
remindctl add --title "Call mom" --list Personal --due tomorrow
```

**Pitfall — positional title trap:** `remindctl add <title>` takes the **first positional argument as the title**, not the list name. Always use `--title` and `--url` explicitly.

### Due Time vs Alarm

`--due` sets the reminder's due date; `--alarm` sets the notification trigger. They are different fields — pass `--alarm` explicitly when an earlier nudge is wanted, and verify with `remindctl today --json`.

### Complete / Delete

```bash
remindctl complete 1 2 3     # by ID or prefix
remindctl delete 4A83 --force
```

### Non-local timezones — pass explicit UTC

`--due` with a plain `YYYY-MM-DD HH:mm` is interpreted in the machine's local timezone, NOT the user's chosen timezone. For a non-local time, convert to UTC and pass explicit ISO 8601 UTC, e.g.:

```bash
remindctl edit 4A83 --due "2026-12-26T05:30:00Z"
```

Verify with `remindctl info <id>` after the edit — the local display may show an earlier local time, which is correct.

### Bulk audits / overdue scans — export, don't search

`remindctl search "<keyword>"` returns noisy false positives. For "all pending items past deadline" or category audits:

```bash
remindctl export --export-format json -j > reminders.json
```

Then filter in Python: `isCompleted == false`, compare `dueDate[:10]` against today, match keywords over `title` + `notes`. Report both sets (past-deadline and not) with IDs.

### Editing

```bash
remindctl edit <id> --title "New title"
remindctl edit <id> --due "YYYY-MM-DD HH:mm"   # local machine timezone
remindctl edit <id> --due "2026-12-26T05:30:00Z" # explicit UTC (non-local timezone)
remindctl edit <id> --clear-due
```

## Date Formats

Accepted by `--due` and date filters: `today`, `tomorrow`, `yesterday`, `YYYY-MM-DD`, `YYYY-MM-DD HH:mm`, ISO 8601 (`YYYY-MM-DDTHH:MM:SSZ`).

## Rules

1. When user says "remind me", clarify: Apple Reminders vs agent cron/alert
2. Always confirm reminder content and due date before creating
3. Use `--json` for programmatic parsing
4. **Search before create**: when the user dictates journal text to "clean up", first search existing reminders (fuzzy-match in Python) — they usually mean an existing entry

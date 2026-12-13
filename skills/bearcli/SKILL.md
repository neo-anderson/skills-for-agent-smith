---
name: bearcli
description: "Bear notes via Shiny Frog's official bearcli (Bear 2.8+)."
version: 0.3.0
author: neo-anderson
license: MIT
platforms: [macos]
metadata:
  hermes:
    tags: [bear, notes, bearcli, macos, markdown, Apple]
    related_skills: [obsidian, youtube-metadata]
  openclaw:
    emoji: "\U0001F43B"
    requires:
      os: [darwin]
---
# Bear Notes (bearcli)

Drive the local Bear notes database through `bearcli`, the official CLI bundled inside Bear 2.8+. Everything is local — no network, no auth.

**Official CLI only:** `bearcli` here means **Shiny Frog's BearCLI** bundled in Bear 2.8+ (introduced alongside the Claude Connector and MCP server: https://blog.bear.app/2026/04/bear-2-8-bearcli-claude-connector-and-mcp-server/). It is NOT `grizzly` (tylerwince/grizzly, a third-party CLI driving Bear via the x-callback-url scheme) and NOT michel-tricot's unrelated `bearcli` — see Pitfalls. Notably, OpenClaw ships a bundled `bear-notes` skill written for **grizzly** that predates BearCLI; it intentionally uses a different skill name so the two never shadow each other — prefer this one on Bear 2.8+. Full command reference covered below: read, search, create, edit, tags, pins, attachments.

The MCP server (`bearcli mcp-server`) exists for MCP-only clients; agents should prefer the CLI directly: same operations, scriptable, `--format json`, zero connector setup.

## When to Use

- User mentions Bear, Bear notes, or asks to read/search/create/edit their notes on this Mac.
- Scripted note automation, cron digests, piping note content into other tools.
- Don't use for: Obsidian vaults, Apple Notes, or remote/cloud note services.

## Link titles

When creating or refining a note that contains links, resolve each link's actual title before writing:

- **YouTube links — use the `youtube-metadata` skill.** Run its `scripts/youtube_metadata.py` with the `--title`/`-t` flag (one title per URL). Never invent, guess, or truncate the title.
- **Other links:** fetch the page and use its real `<title>` (or `og:title`) as the link text.
- Format as `[<resolved title>](<url>)` — never a bare URL or a placeholder like `[video]`.
- **Subagent pattern:** when a note has many links, spawn a subagent (if available in the client) to resolve all the link titles while the main thread works on the note's overall content (structure, summary, tags, related-note check). The subagent returns a URL → title map; the main thread applies it.
- **Internal `[[wikilinks]]:** resolve the target note's exact title programmatically — the first line of `bearcli cat <id>` (strip the leading `#`) or the `title` field from `create`'s JSON — and build the link from that string. Never retype it: titles differ by curly vs straight apostrophes and em-dash vs hyphen, and a retyped wikilink silently fails to resolve.
- **Bidirectional links when they add value:** cross-note links should usually go both ways — from the source note to the target, and from the target back to the source. Example: a treatment conclusion links to the relevant lab-results note, and the lab-results note gains a line about the conclusion linking back to where it was added. Skip the backlink when it isn't relevant: passing or tangential mentions ("Patient had trouble sleeping, possibly due to [[Caffeine]]"), or general reference/definition notes (a treatment note links [[Ibuprofen]] or [[Blood Pressure]] for context — backlinking from those reference notes to every mentioning note would clutter them with noise).
- **Trailing related-notes list → `## Related Notes`:** when listing relevant notes at the bottom of a note (as opposed to inline mentions in the body), put them under an H2 section titled `## Related Notes`.
- Resolve titles at the time you write, not from memory — pages change.

## Prerequisites

The binary lives inside the app: `/Applications/Bear.app/Contents/MacOS/bearcli`. **Always invoke it by absolute path** — see the collision pitfall below.

Gate check via `terminal` before anything else:

```bash
/Applications/Bear.app/Contents/MacOS/bearcli --version
```

- Binary missing → installed Bear is older than 2.8. Tell the user to update Bear (2.8+ ships bearcli); don't fall back to reading Bear's SQLite DB directly.
- Verified against Bear **3.0.4**. The 2.8-era surface differs (no `app` subcommand; hash was a `show` field) — when in doubt, `bearcli help all` wins.
- Convenience shim (optional, one-time): `mkdir -p ~/.local/bin && printf '#!/bin/sh\nexec /Applications/Bear.app/Contents/MacOS/bearcli "$@"\n' > ~/.local/bin/bearcli && chmod 755 ~/.local/bin/bearcli`. Aliases don't reach scripts/cron; a PATH shim does.
- `bearcli help all` prints the complete authoritative reference in one shot — trust it over this skill when they disagree.

## How to Run

Run everything through your agent's shell/terminal tool. Use `--format json` whenever output will be parsed; mutating commands are **silent on success** — check exit code, not output.

**Temp files:** every `/tmp/<...>` path in this skill means the agent's designated scratch dir (`$TMPDIR`), never the system `/tmp` — the runtime designates and prunes it, and the system temp may be restricted.

**Note structure:** the title is the note's only H1 (`# Title`; `create` produces it from the title argument or the first heading line). Every top-level section in the body is an H2 (`## Section`) — never H1; nest subsections as H3+ beneath their H2.

## Quick Reference

Identify notes by id (positional) or `--title "Exact Title"` (case-insensitive). Short id prefixes resolve for ACTIVE notes only — trashed/archived notes need the full UUID. Read commands accept `--format json|csv|tsv` and `--fields`; mutating commands print nothing, take no `--format`, and signal via exit code (`create` is the exception: it returns JSON).

**Read**
```bash
bearcli list --format json --fields id,title,tags,modified   # active notes
bearcli list --tag work --format json                        # incl. nested child tags
bearcli list --location trash --format json                  # locations: notes (default), trash, archive, all
bearcli list --location all --count --format json            # count incl. archive+trash
bearcli search "@today @todo #work" --format json            # Bear query syntax (below)
bearcli search --query "- [ ]" --fields id,title,matches --format json   # queries starting with -
bearcli search "@pinned #proj" --sort modified:desc --limit 20 --format json
bearcli show --title "Mars" --format json --fields all       # metadata: id,title,locked,tags,length,created,modified,pins,location,todos,done,attachments (content only via all,content)
bearcli cat --title "Mars" --format json                     # raw Markdown; JSON = {content, hash} — the hash guards writes
bearcli cat <id> --offset 0 --limit 500 --format json        # byte range
bearcli outline <id> --format json                           # section addresses + byte ranges; addresses are copyable
bearcli search-in --title "Mars" --string "water" --context 160 --format json  # also searches attachments
```

**Write** (`--content` omitted → reads stdin; `\n`/`\t` escapes interpreted)
```bash
bearcli create "Note Title" --content "Body" --tags "work,draft" --format json   # returns id,title,tags only; title becomes a leading # heading
bearcli create --content "# Quick Capture\n..." --format json      # title from first line
bearcli create "Daily Log" --if-not-exists --format json           # no duplicate titles
bearcli append <id> --content "New paragraph"
bearcli append --title "Journal" --content "Entry" --position beginning
bearcli append <id> --content "- [ ] item" --section "## Tasks"    # scoped to one section (address from outline)
bearcli edit <id> --find "TODO" --replace "DONE"                   # first exact match
bearcli edit <id> --find "cat" --replace "dog" --all --word        # all whole-word matches
bearcli edit <id> --find "## Notes" --insert-after "\nNew line"    # also --insert-before
bearcli edit <id> --find "stale line" --delete                     # delete the match
bearcli edit <id> --section "## Tasks" --find "x" --replace "y"    # section scoping disambiguates recurring text
bearcli overwrite <id> --base <hash> --content "# Full replacement" # hash from the immediately preceding cat
```
`cat`, `append`, `edit`, `overwrite`, `search-in`, `outline` all accept `--section "<heading line>"` to confine the operation to one section.

**Tags** (names with or without `#`; `/` nests)
```bash
bearcli tags list --format json            # all tags; or <id> / --title X for one note
bearcli tags add <id> work "work/meetings" # also --title X
bearcli tags remove <id> draft wip
bearcli tags rename work job               # across all notes; --force merges into existing
bearcli tags delete draft                  # from all notes
```

- **Memory / diary / reflection note titles:** Start the title with `YYYY-MM-DD - <Title>` (e.g. `# 2026-12-01 - Reflections on ...`).
- **Tagging workflow — discover before you tag.** Before applying tags, list what already exists so you reuse the right (usually nested) tags instead of inventing new ones: `bearcli tags list --format json` (or `--title X` for one note's current tags). Match existing subtags — e.g. prefer `#me/family/Gina/marriagefix` over a flat `#marcounseling`, and a negative note's subtag (`#me/family/Gina/Negative`) over reusing a positive one (`#me/family/Gina/Fun`). For `create`, pass tags inline (`--tags "a,b/c"`); for an existing note, use `tags add <id> ...`. When the user asks to "tag with X and an existing subtag," resolve the existing subtag from the list and apply it explicitly rather than assuming.

**Only existing tags — ask before creating any.** Apply only tags that already exist in the library. If none of the existing tags fit what the user asked for, or if you have a better recommendation (e.g., an existing nested tag matches better than the user's suggestion), surface 2–3 concrete suggestions and let the user pick before creating or applying anything new — including tags the user named that don't exist yet. Never silently invent a tag; Bear doesn't create subtags implicitly and a wrong nest is hard to clean up later.

**Pins / location / open**
```bash
bearcli pin list --format json             # every pin context; or <id> for one note
bearcli pin add <id> global                # or tag contexts: pin add <id> work projects
bearcli pin remove <id> global
bearcli trash <id> | archive <id> | restore <id>   # trash is soft-delete; restore by FULL id (prefixes stop resolving once trashed)
bearcli app open --title "Mars" --header "Moons" --edit   # reveal in Bear; also --new-window --float --selection-text
bearcli app get-selection                          # what the user currently has selected in Bear
```

**Attachments** (note-id required form shown; --title also works)
```bash
bearcli attachments list <id> --format json
cat photo.jpg | bearcli attachments add <id> --filename photo.jpg   # literal cat pipe: bearcli reads bytes from stdin
bearcli attachments save <id> --filename photo.jpg > photo.jpg   # refuses on TTY; --format json gives base64
bearcli attachments delete <id> --filename photo.jpg
```

**MCP (only when configuring ANOTHER client — Claude Code, Cursor, etc.)**
```json
{"mcpServers": {"bear": {"command": "/Applications/Bear.app/Contents/MacOS/bearcli", "args": ["mcp-server"]}}}
```
Supports tag scoping (Only tags / Exclude tags) in clients that expose it. Agents driving the CLI directly never need this.

## Choosing the target note

When the user names a note loosely ("the monitor note") and several notes match, resolve by subject specificity:

- **Subject-specific content goes in the subject's own note.** A product/hardware note (e.g. "Alienware AW3926QW Monitor") is the home for that thing's settings, quirks, and history; a generic knowledge note (e.g. "Monitor") is for cross-subject reference only.
- When you move content out of a note, leave a pointer behind: `Moved to [[Target Note]] — <one-line summary>.` The user's library also uses `> Moved from [[...]]` at the top of a note.
- If two candidates are equally specific and you can't tell which the user means, ask — don't guess and force a rewrite.

## Capturing small insights — running notes

For one-line observations the user wants to keep (clever names, quotes, findings) and expects more of the same kind, use ONE running list note, not a note per instance:

- Title = the class ("Clever Software Names"), not the instance — the collection stays findable as it grows.
- Entry = one self-contained bullet: `- **Subject** — context. Why it matters.`
- New instance → `append` a bullet to the running note; only break out to a standalone note when the subject grows its own reference content.
- When the user asks "how should I capture/record this," they want the PATTERN, not an execution or a research detour: answer in 2–3 lines (title / entry format / tags — tags per discover-before-you-tag), then apply it. No vendor lookups or page fetches before answering.

## Procedure: editing an existing note

0. **Snapshot before any modification.** Save a full copy of the note to `/tmp/<slug>_before_<id8>.md` (content via `cat`, plus `attachments list` metadata) before the first write. Never edit without this; it is the undo backup. Ask the user before deleting the snapshot.
1. `search` / `show --title X` to resolve the note id. Completion: exactly one intended note.
2. `cat <id> --format json` to read content and capture its `hash` **immediately before writing** — any intervening write invalidates it (`Note has changed since last read`).
3. Prefer the narrowest mutation: `edit --find/--replace` beats `overwrite`; pass `--section` (address copied from `outline`) when the find text recurs.
4. For `overwrite`, pass `--base <hash>` from step 2 back-to-back. On the changed-since-read error: re-`cat`, re-apply, retry once.
5. Verify: exit code 0, then `cat` again and confirm the change landed before reporting success.

### Workflow: multi-block edits (write to /tmp first)

When an edit touches several spots, multiple `edit --find` calls can't share state reliably — instead:
1. `cat <id> --format json` to read the full note.
2. Perform all your edits in a **Python script that writes the result to a file in `/tmp/`** (e.g. `/tmp/<slug>_new.txt`). Doing it in Python (not inline `-c`) keeps the command line short and avoids the danger-pattern matcher flagging risky-looking text inside a write payload.
3. Review the `/tmp/` file — this is your **diff and undo backup**: if something's wrong, re-run the script or hand-edit the file and re-apply. Nothing has touched Bear yet.
4. `cat <id> --format json` to mint a fresh hash, then `bearcli overwrite <id> --base <hash> --content "$(cat /tmp/<slug>_new.txt)"` — no `--format`. (The hash is required; omitting it fails with "Note has changed since last read" even when nothing changed — mint it from the `cat` that just preceded the overwrite.)
5. Re-`cat` the note and diff against the `/tmp/` file to confirm every change landed.
6. **Ask the user before deleting the `/tmp/` files** — they're the only copy of the pre-edit state and the diff. Don't silently remove them; offer to.

## Search syntax (all of Bear's)

Text terms, "exact phrases", negation, `#tag`, `!#tag`, `#*/tag` (any subtag), date mods `@today @yesterday @last7days @date(YYYY-MM-DD)`, state mods `@todo @done @task @pinned @tagged @untagged @title @images @files @attachments @code @locked @readonly @empty @untitled @wikilinks @backlinks @ocr`.

## Pitfalls

- **Third-party name collision:** an unrelated PyPI/Homebrew tool (`michel-tricot/tap/bearcli`, "the missing open-source CLI") shares the name with a *completely different command set* (`note get`, `--fuzzy`, `export`). A `bearcli` found on PATH may be the wrong one. Always use the absolute app path; confirm with `--version` and `help all` if in doubt.
- **grizzly ≠ bearcli:** `tylerwince/grizzly` is another third-party Bear CLI (Go, x-callback-url scheme, token files, callback servers) with entirely different syntax. OpenClaw's bundled `bear-notes` skill targets grizzly and predates Bear 2.8's official BearCLI — never mix their commands.
- **Encrypted notes** (`@locked`) can be listed and searched-by-title but never read or edited — expect failures, don't retry with `--force`.
- **Silent writes:** success prints nothing; mutating commands (except `create`) reject `--format`. Exit code is the signal.
- **Section addresses are literal heading lines** — `# Tasks` and `## Tasks` are different sections; a wrong address fails with "No section matched the address". Copy addresses from `outline`.
- **Hash model (Bear 3.x):** `show` has no hash field; the write-guard hash is minted only by `cat --format json` (`{content, hash}`). Use it back-to-back — don't cache hashes across other writes.
- **Build overwrite payloads from the FRESH cat, never from an earlier read.** The hash guard only covers the seconds between `cat` and `overwrite` — a payload assembled from content read in a previous turn/session passes the guard but silently flattens any edits the user made in between. Re-`cat` immediately before composing the new content, and diff the payload against that fresh read, not against memory.
- **Attachment protection:** `edit`/`overwrite` refuse edits that would orphan attachments. Read the rejection message; use `--force` only after the user accepts it.
- **Confirm before destructive/broad ops:** `trash`, `overwrite`, `tags rename/delete`, `attachments delete`, `edit --all`, `pin remove`, anything with `--force`.
- **Danger-pattern false positives:** some agent clients route command text through an approval/danger matcher before executing; risky-looking text *inside* a write payload (an updater command or `rm` usage mentioned in the note, say) can flag the whole invocation and stall it to timeout without applying the edit. Fix: write the payload to a file first, then pass it as `--insert-after "$(cat file)"` so the command line itself stays clean; always re-`cat` to confirm the write landed.
- **`&` trips the foreground backgrounding guard:** a literal `&` in a command line (e.g. "Coloring & Painting", "$130") makes the terminal tool think you're backgrounding a process and refuses the foreground call. Write the body to a `/tmp/<slug>.md` file and pass it via `--content "$(cat /tmp/<slug>.md)"` — the `&` never reaches the command line. Same fix covers `[[wikilinks]]` getting mangled by shell history expansion when built inline.
- **Use `[[wikilinks]]` for cross-note links:** cross-note links render as backlinks. Always prefer `See also: [[Note Title]] (<id>)` over the plain-text form. Build it in a `/tmp` file, not inline, so the `[[...]]` survives verbatim — then re-`cat` to confirm.
- **Bear strips trailing newlines on save:** after an `overwrite`, a raw `diff` against your intended file reports a false mismatch ("No newline at end of file") and exits 1, which also breaks `&&` chains. Normalize both sides (`.rstrip("\n")`) before comparing.
- `edit --find` matches literal text (it does not interpret `\n`/`\t` escapes like `--content` in `create`/`append` — use single-line matches or `overwrite` for multi-line edits).
- Search queries starting with `-` (e.g. `- [ ]`) parse as flags — pass them via `--query "..."`.
- Queries need quoting; `@` mods and `#` tags break unquoted in zsh/bash (`#` starts a comment, `@` is fine but be consistent — single-quote everything).
- `--title` matching is exact title, case-insensitive — not fuzzy; use `search` to discover titles first. Exact also means an em-dash (`—`) vs hyphen (`-`) or any stray character fails it. When `--title` returns `note_not_found`, resolve by **id** from `list`/`search` (which always works) rather than guessing a title.
- **Large-library `list` truncation:** `bearcli list --format json` outputs one giant single-line JSON array that can exceed terminal output limits on large note libraries and is awkward to line-search. Prefer targeted `bearcli search` queries or `bearcli list --format tsv --fields id,title` when scanning titles across all notes.
- Bear must exist at `/Applications/Bear.app`; adjust if installed elsewhere (check with `mdfind "kMDItemCFBundleIdentifier == 'net.shinyfrog.bear'"`).

## Verification

```bash
/Applications/Bear.app/Contents/MacOS/bearcli --version
/Applications/Bear.app/Contents/MacOS/bearcli list --limit 1 --format json --fields id,title
```
Both exit 0 with JSON → working. After any write, re-`cat`/`show` the note and diff against intended content before reporting success.

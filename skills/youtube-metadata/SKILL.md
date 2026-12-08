---
name: youtube-metadata
description: "Grab YouTube page metadata (title, uploader, views, likes, duration, upload date) via yt-dlp, with a title-only flag."
version: 0.1.0
author: neo-anderson
license: MIT
platforms: [macos, linux]
metadata:
  hermes:
    tags: [youtube, metadata, web, video]
    related_skills: []
  openclaw:
    emoji: "📺"
    requires:
      bins: [yt-dlp, python3]
---

# YouTube Metadata

Resolve a YouTube link's real metadata (title first) from its own page instead of guessing.

## When to Use

- You need the actual title of a YouTube video — e.g. before writing a markdown link with a real title, or summarizing a video in a note or digest.
- Any YouTube link encountered in a note, email, or doc — resolve the title via the bundled script rather than inferring it from the URL or the surrounding context.

## Procedure

1. **Check the dependency.** `yt-dlp` must be on `PATH` (`command -v yt-dlp`; install via your package manager, e.g. `brew install yt-dlp` on macOS). The script exits with a clear error if it's missing.
2. **Run the bundled script** (`<this skill>/scripts/youtube_metadata.py`) with one or more YouTube URLs:
   - Default: prints JSON to stdout — `title`, `uploader`, `id`, `view_count`, `like_count`, `duration_string`, `upload_date`, `webpage_url`.
   - `--title` / `-t`: prints only the title(s), one per line — use this when only the title is needed.
3. **Wrap the result in a markdown link**: `[<title>](<url>)` — put the resolved title in the link text, never a guessed or truncated placeholder like `[video]`.
4. Handle partial failure: per-URL errors print to stderr and exit 1, but the other URLs still print. Do not treat a non-zero exit as "stop entirely" — report the failures.

## Output contract

- `--title` mode prints one line per URL: the resolved title, nothing else. Safe to use in shell substitution.
- JSON mode prints one JSON object per URL (an array when multiple URLs are passed). Fields are omitted when absent rather than "null".

## Pitfalls

- Don't hardcode videos, titles, channel names, or video IDs in notes/skills — metadata is harvested at runtime from the URL. Placeholders like `<video-id>` are fine in examples.
- Non-deterministic titles: a video can be re-titled; always resolve at the time you need the title.
- Do not conflate the YouTube channel name with a personal identity — report what the page says, not what you assume.
- Cookies/VPN: if `yt-dlp` fails with a bot-check error, report it — do not try to bypass.

## Verification

- The script prints JSON (or a title line in `--title` mode) for a real link, matching what's on the page.
- Exit code 0 with a valid, well-formed result; errors exit non-zero with a stderr line per failure.

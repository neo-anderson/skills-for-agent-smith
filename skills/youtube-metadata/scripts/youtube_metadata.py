#!/usr/bin/env python3
"""Fetch YouTube page metadata via yt-dlp.

Usage:
  python3 youtube_metadata.py <url> [url ...]        # JSON metadata to stdout
  python3 youtube_metadata.py <url>... --title|-t    # title(s) only, one per line

Requires: yt-dlp on PATH (https://github.com/yt-dlp/yt-dlp).
"""
import argparse
import json
import shutil
import subprocess
import sys

FIELDS = ["id", "title", "uploader", "view_count", "like_count", "duration_string", "upload_date", "webpage_url"]


def fetch(url, timeout):
    out = subprocess.run(
        ["yt-dlp", "--dump-json", "--no-playlist", "--no-warnings", "--no-progress", url],
        capture_output=True, text=True, timeout=timeout,
    )
    if out.returncode != 0:
        err = (out.stderr or "").strip().splitlines()
        raise RuntimeError(err[-1] if err else "yt-dlp failed")
    try:
        data = json.loads(out.stdout)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"could not parse yt-dlp output: {e}")
    item = {k: data.get(k) for k in FIELDS if data.get(k) is not None}
    item["url"] = url
    return item


def main():
    ap = argparse.ArgumentParser(description="Fetch YouTube page metadata (yt-dlp).")
    ap.add_argument("urls", nargs="+", help="YouTube URL(s) to fetch")
    ap.add_argument("--title", "-t", action="store_true", help="print title only (one per line)")
    ap.add_argument("--timeout", type=int, default=120, help="per-URL timeout in seconds (default 120)")
    a = ap.parse_args()

    if shutil.which("yt-dlp") is None:
        print("error: yt-dlp not found on PATH — install it (e.g. 'brew install yt-dlp')", file=sys.stderr)
        sys.exit(2)

    results, errors = [], []
    for url in a.urls:
        try:
            results.append(fetch(url, a.timeout))
        except Exception as e:
            errors.append((url, str(e)))

    if a.title:
        for r in results:
            print(r.get("title") or "")
    else:
        output = results[0] if len(results) == 1 else results
        print(json.dumps(output, indent=2, ensure_ascii=False))

    for url, err in errors:
        print(f"error: {url}: {err}", file=sys.stderr)

    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()

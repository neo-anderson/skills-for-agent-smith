---
name: plain-english
description: "Write replies, reports, and notes in plain short sentences."
version: 0.1.0
author: neo-anderson, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [writing, communication, plain-english, readability, reports]
    related_skills: [obsidian-note-authoring, obsidian]
  openclaw:
    emoji: "💬"
---

# Plain English Skill

Write replies, reports, and notes so they are easy to read. Short sentences, plain words, one idea per line. This skill is about how the text is wrapped — the facts, numbers, and exact names stay untouched.

## When to Use

- Every reply to the user, especially findings, audits, and multi-point answers.
- Notes filed in a vault or wiki — the `obsidian-note-authoring` skill defers prose style to this one.
- Any draft the user will read: summaries, status reports, comparison results.
- Don't use for: verbatim transcription (screenshots, external docs), the user's own quoted words, code and config values — those stay exact as given.

## The Rules

1. **Short sentences.** One idea per sentence. If a sentence carries two ideas, split it.
2. **Plain words.** Say "start-up time", not "warm-up latency". Name a config key only when the reader needs it — never more than one per line.
3. **One idea per line.** Bullets and numbered lists. Start each item with the point in bold.
4. **Big points first.** Group findings by importance. Label the small ones ("smaller points, not about X").
5. **Numbers, not adjectives.** "33 GB" beats "large". Concrete values beat vague claims.
6. **Describe by content, not coordinates.** Say "the heading about the old model", not a line number. Line refs only when the user asks for an edit.
7. **Match length to weight.** A one-line question gets a one-line answer. Never pad.
8. **Tables for comparisons.** Keep them narrow (2–4 columns), one row per item, with a blank line before the table.
9. **End a multi-point answer with one clear next-step question.**

## Before / After

Before (dense):

> The scheduler paragraph's claim that the setting was first introduced on 15 Dec is stale relative to the 18 Dec entry-scoping migration — the config now carries per-entry values, contradicting the config section's own annotation.

After (plain):

> The note says the setting was first added on 15 Dec. On 18 Dec it moved into each entry's own section. The note's two sections now disagree.

Same facts. The plain version wins on: split sentences, named dates, said what broke.

## Pitfalls

- Plain ≠ simplified facts. Exact names (config keys, model names, file names, numbers) stay verbatim — simplify the prose around them, never the terms.
- Every number and claim from the dense version must survive. Only the wrapping changes. If a fact gets dropped while simplifying, the skill failed.
- The user's own words stay verbatim. Improve phrasing only where the user has allowed it.
- Don't add filler to "sound plain" — "basically", "in other words", "so to speak" are noise.

## Verification

- Read each sentence in your head: one breath, one idea. Two ideas → split it.
- Can a non-expert follow each bullet without opening another file?
- Diff the facts against the dense draft: same numbers, same claims, plainer wrapping.
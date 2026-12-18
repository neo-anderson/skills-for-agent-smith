---
name: parallel-note-drafting
description: "Draft notes via 3 subagent angles, then merge and file."
version: 0.1.1
author: neo-anderson, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [notes, drafting, subagents, fan-out, obsidian, atomic-notes]
    related_skills: [expand-note-skill, obsidian]
  openclaw:
    emoji: "📝"
---

# Parallel Note Drafting (3-Angle Fan-Out)

Turn a completed body of findings — usually a session thread's insights — into one atomic note by fanning out three draft subagents with disjoint angles, reviewing and merging parent-side, gating on user approval, then filing per the vault-authoring skill. The children draft only; the parent owns every claim, the merge, and the vault write.

Any completed thread works — debugging sessions, planning threads, investigations, measurements. The bundle and the angles adapt to the material: numbers for measurements, decisions and diffs for planning, observations for debugging.

## When to Use

- User asks for an "atomic note summarizing the insights of this thread" (or any completed investigation/session worth keeping).
- The material is big enough that a single drafter's structural bias would flatten it — numbers, narrative, and reference tables want different shapes.
- Don't use for: expanding a shorthand note and filing it (use `expand-note-skill`), single-fact notes, or anything needing new measurements — measure first; the fact bundle must carry every number.

## Prerequisites

- A delegation tool that can fan out concurrent subagents and return their final text (any SKILL.md client with task fan-out).
- The user's vault path and its authoring-conventions skill when filing (e.g. `obsidian-note-authoring`); resolve the vault path to a concrete one for file tools (vaults often contain spaces).
- A scratch directory for drafts (the client's temp/cache area).

## Procedure

1. **Build the fact bundle — the main agent's job, before any dispatch.** The parent (not the subagents) collects the evidence: re-read the thread's sources on disk (transcript, logs, configs, command output, files created during the session) — never from memory of the conversation. Extract every claim with a provenance label, e.g. `measured/observed here` vs `published upstream` vs `user-stated`. This bundle is what all three children receive in step 3 — they draft from it and add no new facts. Completion criterion: every claim carries a source tag; nothing rests on recall.
2. **Pre-scout the target vault.** Search for existing notes on the topic, collect exact paths of link targets, hub/summary notes the new note should join, and restatements the new note will supersede. Completion criterion: exact wikilink targets and a stale-restatement list.
3. **Dispatch three draft subagents in one fan-out.** Each brief carries: the full fact bundle (provenance-labeled) plus on-disk paths of source material; one angle (below); the hard rules — no vault writes, no new measurements, draft to the scratch directory only, return the full draft text in the final answer. Angles:
   - **Story** — narrative arc: the question's progression (expectation → delivery → twist → verification → bottom line); jargon defined in plain English at first use.
   - **Reference** — conditions first; tables forward; side-by-side comparisons as the centerpiece (expected vs measured, conditions vs measured); minimal prose between tables.
   - **Insights** — each section opens with its takeaway (bold lead line); lesson-oriented; tightest prose of the three.

   Also give each child: title candidates and the vault's formatting rules (blank line before every table, etc.). Completion criterion: three draft files on disk and three full drafts returned.
4. **Verify children's work against disk, not self-report.** Confirm each draft file exists; re-verify every claim against the fact bundle (numbers: recompute; paths, quotes, config values: confirm on disk); hunt fabricated content (a confident plausible detail is the failure mode). Three drafts agreeing on a claim is confidence; disagreement means stop and reconcile. Completion criterion: every claim traced; a per-draft verdict written.
5. **Review and merge — the parent owns it.** Pick the skeleton (usually the story arc), fold in the best of the other angles (conditions table, takeaway leads, evidence tables), resolve title candidates against the vault's title conventions (terse subject or claim; no scope qualifiers). Report the per-draft verdict: what was adopted, what was rejected and why. Completion criterion: one merged draft.
6. **User gate.** Show the merged draft with your recommendations, the three subagents' draft titles (so the user sees what was considered and can override the pick), and the per-draft verdicts; ask for suggestions; wait for explicit approval. Completion criterion: the user says go.
7. **File per the vault-authoring skill.** Same-pass backlinks at point of use; live-system notes restating changed facts updated in the same pass; the vault's link-graph checker run once on the merged result. **If the vault conventions conflict with the note shape the user asked for — title framing, hub-vs-atomic shape, backlink scope — alert the user before writing; never silently deviate.** Completion criterion: note on disk, links landed, checker clean, report delivered.

## Subagent Brief Template

```text
Draft an atomic <target> summarizing a completed session thread. Write the draft to
<scratch>/insight-draft-<angle>.md and return the FULL draft text in your final answer.
Do NOT write anything into the vault. Do NOT run any measurements — draft only from
the fact bundle below. YOUR EMPHASIS: <one angle, its structure rules>.

FACT BUNDLE (provenance-labeled):
  [measured/observed here YYYY-MM-DD]  <claim + source path>
  [published upstream]                 <claim + source doc/section>
  [user-stated]                        <claim>

FORMAT: plain English; bullets and tables for readability; blank line before every
table; define jargon at first use; end with a bottom-line section.
```

## Pitfalls

- **Anchors reconstructed from stale context fail.** Re-read every file fresh before patching it — a compressed summary or an earlier read is not the live file (measured: a backlink batch built from reconstructed text missed on 3 of 12 patches; the live config used a different schema than the summary implied).
- **Children self-report.** "File written" is a claim, not a fact — verify every draft on disk.
- **Execution order is not correctness.** A fan-out may report as sequential batches even when it ran in parallel (check transcript timestamps before concluding either way); disjoint outputs are what make the merge safe.
- **Never let draft children write to the vault.** Parallel read-then-patch windows over one note silently revert each other (the vault-authoring skill's disjoint-ownership rule); drafts belong in scratch until the merge.
- **Scope-qualified titles creep in.** Children propose titles like `<subject> (<stack> on <device>)`; the vault convention is terse subject or claim only — reject the qualifier, keep the detail in the intro line or tags.

## Verification

- Three draft files on disk; every claim in the merged draft traces to a provenance-labeled bundle entry.
- Per-draft verdict reported (adopted / rejected, with why), and the user gate showed the three draft titles.
- User approved before the vault write; any convention conflict surfaced to the user rather than silently worked around.
- Note filed with same-pass backlinks; link-graph checker reports zero problems.
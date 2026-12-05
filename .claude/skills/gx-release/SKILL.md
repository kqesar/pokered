---
name: gx-release
description: Cut a Pokémon GX release from a candidate branch - gate, one squash commit on the published tag, record commit, annotated tag, BPS patches, spoiler and credit checks. Prints the push commands, never pushes. Arguments - version, candidate.
context: fork
agent: general-purpose
model: sonnet
effort: high
arguments: [version, candidate]
---

# Releasing GX `$version` from `$candidate`

Read docs/release.md first (patch format, release.json, notes). You do not push or move anything outside the
repository: you PRINT the push commands for the coordinator. Private steps (the release page, the Drive copy, the
played ROM) follow the private file named in `CLAUDE.local.md`, and only the coordinator performs them.

## 1. Gate
- There is a `gx-reviewer` verdict SHIP (or FIX-THEN-SHIP with every fix applied) on `$candidate`, and the full suite
  has 0 FAIL on that exact commit. If either is missing, stop and say which.
- `$candidate` contains the published tag of the previous release: `git merge-base --is-ancestor <tag> $candidate`.
  If not, stop.
- `make check` clean, both ROMs build, ROM0 floors hold.

## 2. Squash
- Archive the candidate first (a ref plus a bundle), so nothing is lost.
- One squash commit: `git commit-tree <candidate tree> -p <published record commit>` with an English message (short
  title, why). Then a record commit (docs: record release `$version`) and an annotated tag `gx-$version`.
- No attribution lines in any message or in the tag (the bash guard denies them).
- If the published branch already holds commits after the previous record (pushed .claude or tooling work), do not
  squash: that needs a force-push, which is never done. Tag the candidate itself and put the record commit on top
  (12.1 did this); say so in the record.
- A fix-only release is numbered X.Y.Z (docs/release.md), so the page keeps the last feature release as "new".

## 3. Build and patches
- Build the release ROM from `git archive` of the squash commit, out of tree.
- Produce the BPS patch from every earlier release to this one (`tools/gx/release/make_bps.py`), apply each with
  `apply_bps.py` and verify the result byte for byte. Run `tools/gx/tests/tooling/release_bps.py`.

## 4. Texts and compatibility
- Notes, credits and page data pass `tools/gx/release/spoilers.py` (run `tooling/b17_spoilers.py`): no Johto content
  named.
- README credits and `CREDITS_FR` in `make_release.py` are in step (a test checks it).
- Save compatibility: open real saves from every earlier published release with the new ROM (skill `gx-test`);
  the save stamp rule of docs/save-v6-plan.md holds.
- Link: the release talks to the older releases and to pret/master Red.

## 5. Report (one line per item)
Squash sha, record sha, tag, patch list with sizes and verification, test counts, and the exact push commands (branch
and tag) for the coordinator. Anything that blocked the release goes first.

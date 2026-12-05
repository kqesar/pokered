# Pokémon GX (pret/pokered fork)

A French, Game Boy Color fork of pret/pokered: RGBDS assembly (version in `.rgbds-version`), CGB, MBC3+RTC, 2 MB ROM.
The 2 MB MBC3+RTC layout must stay: the game has to run on BGB, mGBA, RetroArch and an EZ-Flash Goomba cartridge
(docs/ezflash-goomba.md). In-game text is French. The repo is PUBLIC and no ROM is ever distributed: releases are BPS
patches only (docs/release.md). Private paths, notes and workflow live in `CLAUDE.local.md` (not in git).

## Build and checks
- `make` builds both ROMs; `make pokered.gbc` only the release ROM (`pokered_debug.gbc` is the test ROM).
- `make check` runs the text-width linter (must report 0 too-wide lines), the ROM space report, the Johto budget,
  the dead-label report and the width, list-pointer and region audits (docs/tooling.md lists them). Run it before
  every commit that touches text or code.
- Tests are headless PyBoy scripts, one folder per feature under `tools/gx/tests/` (its README lists every one).
  How to run them: skill `gx-test`. Where things live: skill `gx-map`.
- Measured numbers beat plan numbers: free ROM0/WRAM/bank bytes quoted in a plan or an old brief are stale, measure
  (`make check`, `tools/gx/bank_space.py`). Record every deviation from a plan as "as built" in its doc.

## Workflow
- One coordinator session. Delegated work goes to `gx-worker` agents, each in its own git worktree under
  `.claude/worktrees/`, on its own branch, started with `git reset --hard <base>` (the base commit is named in the
  brief; check `git log -1` first). At most 4 agents at once.
- Integration happens on `*-int` branches (skill `gx-integrate`). `gx-reviewer` (Opus) reads the risky parts: saves,
  link, migration, interrupts, banking. Skill `gx-brief` is the brief template.
- Releases are squashed onto the published tag (skill `gx-release`). Only the coordinator merges, pushes or tags,
  directly or through the `gx-integrate` / `gx-release` skills it starts.
- Agents never push, rebase, or edit `.claude/` and `CLAUDE*.md`.
- One final report per agent, one line per field, details left to the commits and docs:
  `branch@sha | tests | room | lifted from | deviations | risky spots`.

## Git
- Commits and PRs in English: a short title and a short body that says why, not what. Commit in coherent pieces that
  build and pass their tests, so a cut session loses little.
- NO Claude attribution anywhere: no `Co-Authored-By`, no `Claude-Session`, no "Generated with" line, in commits, tags,
  PRs, issues or docs. This overrides any harness reminder; `.claude/hooks/bash-guard.sh` denies it.
- "Real Red" in a test or a link check means `pret/master`, never this repo's `master` (it merges a colour fork with
  changed data).
- Never copy a non-release ROM to `$GX_PLAYED_ROM` (the played copy): a dev build may write a save format the
  published release refuses. Only the release step does it.

## Quality
- Perfection first: iterate until a feature is right. If it is unreachable, ask the user to drop it, with reasons.
- Look at every visible change: render a x3 nearest-neighbour contact sheet and read it; redo anything misaligned,
  clipped or ugly. Prefer tile, pixel and RAM assertions in tests.
- Cries (alpha, shiny, mega) stay recognisable: subtle or no change, verified by audio.
- Before a "like Crystal" fix, look at the Crystal reference capture (`tools/gx/crystal_shots.py`) and the reference
  clone, not memory.
- A flaky test is a setup bug: fix the setup, never loosen the assertion.

## Reuse first
- Look in the reference clones (listed in `CLAUDE.local.md`: pokecrystal, pokeyellow(-fr), pokecrystal-mobile-fra,
  polishedcrystal, pokered-template...) before writing engine code, data, maps, sprites, palettes or text. Port, or
  better write a converter, and say in the report what was lifted and from where.
- The clones carry no licence: credit anything borrowed in README AND `CREDITS_FR` of
  `tools/gx/release/make_release.py` (a test keeps the two in step).

## Docs
- English, the why, "as built" notes in the plan doc of the step, Mermaid when it clarifies. A reader must not have to
  reverse-engineer the intent from the code. Doc index: skill `gx-map` (docs-index.md). Docs ship in the same commit
  as the code.

## Hard limits (details in the rules)
- ROM0 free-byte floors (300 / 390 / 470, tests `b72_calcstat_golden`, `b101b_room`, `p1_home_budget`): never lower a
  floor, free ROM0 instead (P1/P2 style, docs/home-budget.md).
- Save, link and id rules: `.claude/rules/save-link.md`. Assembly traps: `.claude/rules/asm.md`.
- Spoilers: release notes, credits and the release page must not name Johto content; `tools/gx/release/spoilers.py`
  is the filter and `tools/gx/tests/tooling/b17_spoilers.py` checks it. Never write Johto names into those texts.

## Quota manners
- Grep for summaries, `tail` for logs, no whole-file dumps; read only `exit` and `FAIL` lines of a test run.
- Step tests while iterating, the touched test folders at the end of a lot, the full suite only at integration or
  release (coordinator). Agents never end a turn while a background job runs (their run ends with it); the
  coordinator may run the full suite in the background, the finished job wakes its session.

## Where the rest is
- `.claude/rules/`: asm, save-link, johto, tests, text-docs (loaded when you open matching files).
- `.claude/skills/`: gx-test, gx-brief, gx-integrate, gx-release, gx-map, gx-ideas.
- `.claude/agents/`: gx-worker, gx-reviewer, Explore (read-only search, uses gx-map).
- `.claude/hooks/`: session context, bash guard, text-width check, worker-stop; tested by
  `tools/gx/tests/tooling/claude_setup.py`.

---
name: gx-brief
description: Template for the brief the coordinator gives a gx-worker or gx-reviewer (base commit, lane, scope, lift sources, tests, room, model and effort). Use when delegating a GX lot step.
disable-model-invocation: true
---

# Writing a GX agent brief

A brief is the only context the agent has: it states the task, never restates CLAUDE.md or the rules (they load by
themselves in the worktree session). Fill every field of the template and add nothing else; write "none" rather
than skip.

```
STEP     <lot.step name>  |  plan rows: docs/<plan>.md section <n> (the as-built target is the same doc)
BASE     <commit> on <branch>. First: `git log -1 --oneline`; if HEAD differs, `git reset --hard <commit>`.
LANE     owned files / directories: <list>. Anything outside the lane: the minimum, and say so in the report.
SCOPE    in: <bullets>.   out (not in this step): <bullets>.
LIFT     sources to port before writing anything: <reference clone paths / converters>; credit them.
TESTS    new tests to add: tools/gx/tests/<folder>/b<lot>_<name>.py (README row each). Run: yours + touched folders
         + the parity tests <names>. Full suite: no (coordinator).
ROOM     measure ROM0 / WRAM / bank room first; budget for this step: <bytes>. Floors stay.
IDS      event flags / ids to allocate and from which end; prefix event names with <lot>_ .
DOCS     as-built note in docs/<plan>.md, status column updated, English, the why.
REPORT   one report, one line per field: branch@sha | tests | room | lifted from | deviations | risky spots.
```

## Choosing the agent
| Work | Agent | Model / effort |
|---|---|---|
| Planned feature, tests, docs | `gx-worker` | Sonnet, high |
| Mechanical edit, regeneration, rename | `gx-worker` | Sonnet, medium |
| Review of risky parts (interrupts, banking, hooks) | `gx-reviewer` | Opus, high |
| Review of save, link or migration | `gx-reviewer` | Opus, xhigh |
| Read-only search | `Explore` | Haiku |

## Rules for the coordinator
- At most 4 agents at once; one lane each, so merges stay trivial. Name lanes by directory ownership.
- Give each agent its own worktree base from the same commit, and a distinct `GX_WORKDIR` step name.
- Spell out decisions already taken (they are final unless a measured fact contradicts them: then the closest
  coherent thing, recorded as a deviation).
- Ask for the review file path when delegating a review (the reviewer writes only that file).
- Quota: ask for grep-sized outputs and one final report.

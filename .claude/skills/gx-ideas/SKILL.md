---
name: gx-ideas
description: Propose the next Pokémon GX lot - ranked feature ideas with value, cost, save/link risk and lift source, filtered against rejected ideas. Output is in French.
context: fork
agent: general-purpose
model: opus
effort: high
disable-model-invocation: true
---

# Next-lot ideas

Read, keeping tool outputs short:
1. `docs/next-ideas.md` and `docs/gx-expansion-progress.md` (what exists, what is planned).
2. The measured room: `make check` output and `tools/gx/bank_space.py` (ROM0, banks, WRAM). Do not quote old figures.
3. The private ideas and rejected-ideas sources named in `CLAUDE.local.md`. If that file or those sources are
   missing, say so and work from the docs only.

Drop every idea that was rejected, and every idea that needs the network (online play, servers). Do not re-propose
a rejected idea in other words.

## Output (in French)
A table of ten ideas at most, best first: a shortlist the user can weigh in one read.

| Idée | Valeur pour le joueur | Coût (octets ROM0 / banques / jours-agent) | Risque sauvegarde / lien | Source à réutiliser |
|---|---|---|---|---|

Then one recommended next lot: scope in and out, lanes for at most 4 agents, expected room used, risks, and what the
coordinator must decide. Respect the hard limits of CLAUDE.md (2 MB MBC3, ROM0 floors, save-stable ids, spoiler
rule). Be specific about what is measured and what is an estimate.

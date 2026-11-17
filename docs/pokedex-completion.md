# Completing the Pokédex alone

Goal (roadmap step G1): a single player, on an emulator without a trade partner, can
register the 192 species the Diploma asks for (`NUM_POKEMON - 1`: Mew excluded).

## Audit

`python3 tools/gx/audit_dex.py` reads the game data and prints what a single player
can obtain:

| Source | Read from | Repeatable |
|--------|-----------|------------|
| Wild grass / water | `data/wild/maps/*.asm` | yes |
| Old / Good / Super Rod | Magikarp, `data/wild/good_rod.asm`, `super_rod.asm` | yes |
| Game Corner prizes | `data/events/prizes.asm` | yes |
| Gifts | `lb bc, MON, level` before `call GivePokemon` in `scripts/` | no |
| Static encounters | map objects with a species and a level | no |
| In-game trades | `data/events/trades.asm` (species received) | no |
| One-of-N choices | starters, Mt. Moon fossils: only the first counts | no |
| Evolutions | `data/pokemon/evos_moves.asm` (level, item, stat, Cable Link) | as the base |

A branching evolution needs one copy of the base per branch (Eevee has 8, Tyrogue 3),
so the audit tracks whether a species is repeatable.

## Result (2026-10-14)

This fork already put the Red / Blue exclusives, the three starters, Eevee (Route 1),
Hitmonlee / Hitmonchan (Rock Tunnel B1F) and the GX babies in the wild. The only gap
was the **Mt. Moon fossil choice**: Kabuto / Kabutops (or Omanyte / Omastar) needed a
trade.

Fix: once the player has entered the Hall of Fame, the fossil scientist of the
Cinnabar Lab (CRAMOIS'ILE) (`scripts/CinnabarLabFossilRoom.asm`) gives the fossil that was *not*
picked in Mt. Moon, once (`EVENT_GOT_OTHER_FOSSIL`), when the player talks to him
with no fossil in the bag. If the bag is full he asks to come back.

| | Before | After |
|-|--------|-------|
| Obtainable species | 190 / 193 | 192 / 193 |
| Missing | Kabuto, Kabutops (or Omanyte line), Mew | Mew (event only) |

Once-only species after the fix: Omanyte, Kabuto, Aerodactyl, Snorlax (×2), the three
birds and Mewtwo — none of them branches, so one copy is enough.

Test: `tools/gx/tests/pokedex-completion/g1_other_fossil.py` (video `g1_other_fossil.mp4`).
